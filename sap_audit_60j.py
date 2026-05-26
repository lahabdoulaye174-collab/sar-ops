"""
sap_audit_60j.py
Audit etendu sur 60 jours :
  1) Inventaire de TOUS les MATNR vus dans SAP + leur description + volume
  2) Verification de la correspondance MATNR configures Django <-> realite SAP
  3) Recherche d'eventuels MATNR alternatifs (synonymes ou variants)
  4) Coverage FQ sur 60 jours pour les MATNR configures + tous les MATNR pertinents
"""
import re
import requests
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from requests.auth import HTTPBasicAuth

AUTH = HTTPBasicAuth("OPS", "Sar@S@lleC$2025")
BASE_URL = "http://srv-sap-prod.sar.sn:50000/sap/opu/odata/sap/Z_QM_SAMPLE_RESULTS_CDS"
SAMPLE_URL = "http://srv-sap-prod.sar.sn:50000/sap/opu/odata/sap/QM_SAMPLE_OBJPAG_SRV"
SAP_CLIENT = "100"
API_BASE = "http://10.113.255.74:8002"
FEUILLE_ID = "analyses-laboratoire"

PAT_F_QUART = re.compile(r"\bFQ([1-3])\b", re.IGNORECASE)
PAT_BARE_QUART = re.compile(r"\bQ([1-3])\b", re.IGNORECASE)


def parse_sap_date(s):
    if not s or "/Date(" not in str(s):
        return None
    ts = int(str(s).replace("/Date(", "").replace(")/", "")) / 1000
    return datetime.utcfromtimestamp(ts)


def parse_change_time(time_str):
    if not time_str:
        return (0, 0, 0)
    m = re.match(r"PT(\d+)H(\d+)M([\d.]+)S", time_str)
    if not m:
        return (0, 0, 0)
    return (int(m.group(1)), int(m.group(2)), int(float(m.group(3))))


def load_produits():
    try:
        r = requests.get(f"{API_BASE}/api/tags-ip21/", params={"feuille_id": FEUILLE_ID}, timeout=5)
        r.raise_for_status()
        out = []
        for cfg in r.json():
            if cfg.get("feuille_id") != FEUILLE_ID or cfg.get("source") != "sap":
                continue
            matnr = (cfg.get("sap_matnr") or "").strip()
            if matnr:
                out.append({"app": cfg["field_key"], "matnr": matnr,
                            "plant": (cfg.get("sap_plant") or "").strip()})
        return out
    except Exception as e:
        print(f"[!] {e}")
        return []


def fetch_paged(url, params, batch=500, max_total=30000):
    out = []
    skip = 0
    while True:
        p = dict(params)
        p["$top"] = batch
        p["$skip"] = skip
        r = requests.get(url, auth=AUTH, headers={"Accept": "application/json"},
                         params=p, timeout=120)
        if r.status_code != 200:
            break
        rows = r.json().get("d", {}).get("results", [])
        out.extend(rows)
        if len(rows) < batch:
            break
        skip += batch
        if skip >= max_total:
            print(f"[!] limite {max_total} atteinte (skip={skip})")
            break
    return out


def main():
    today = datetime.utcnow().date()
    start = today - timedelta(days=60)
    print("=" * 80)
    print(f"  AUDIT SAP — 60 derniers jours  ({start} -> {today})")
    print("=" * 80)

    produits = load_produits()
    configured_matnrs = {p["matnr"]: p["app"] for p in produits}
    print(f"\nMATNR configures Django pour 'analyses-laboratoire' :")
    for m, a in sorted(configured_matnrs.items()):
        print(f"  {m}  -> {a}")

    # ===========================================================
    # 1) INVENTAIRE de TOUS les MATNR vus dans Z_QM sur 60j
    # ===========================================================
    print("\n" + "=" * 80)
    print(" 1) INVENTAIRE de TOUS les MATNR actifs dans Z_QM_SAMPLE_RESULTS sur 60j")
    print("=" * 80)

    # Une fenetre sans filtre MATNR mais filtree par date
    f_date = (
        f"ResultCreationDate ge datetime'{start}T00:00:00' "
        f"and ResultCreationDate le datetime'{today}T23:59:59'"
    )
    print("  Fetch Z_QM sur 60j (sans filtre MATNR)...")
    rows_all = fetch_paged(f"{BASE_URL}/Z_QM_SAMPLE_RESULTS",
                           {"$filter": f_date, "$format": "json",
                            "sap-client": SAP_CLIENT, "sap-language": "FR"},
                           batch=1000, max_total=50000)
    print(f"    {len(rows_all)} lignes recuperees")

    by_matnr = defaultdict(lambda: {
        "desc": set(), "short": set(), "lots": set(),
        "samples": set(), "rows": 0, "dates": set(), "plants": set(),
    })
    for r in rows_all:
        m = r.get("MaterialNumber")
        if not m:
            continue
        info = by_matnr[m]
        info["rows"] += 1
        if r.get("MaterialDescription"):
            info["desc"].add(r["MaterialDescription"])
        if r.get("MaterialShortText"):
            info["short"].add(r["MaterialShortText"])
        if r.get("InspectionLot"):
            info["lots"].add(r["InspectionLot"])
        if r.get("SampleNumber"):
            info["samples"].add((r.get("InspectionLot"), r["SampleNumber"]))
        if r.get("Plant"):
            info["plants"].add(r["Plant"])
        d = parse_sap_date(r.get("ResultCreationDate"))
        if d:
            info["dates"].add(d.date())

    print(f"\n  {len(by_matnr)} MATNR distincts actifs en 60j :\n")
    print(f"  {'MATNR':<8} {'Conf?':<7} {'Description':<28} {'Lignes':<8} {'Lots':<6} {'Samples':<9} {'Jours':<7} {'Plants':<10}")
    for matnr in sorted(by_matnr, key=lambda x: -by_matnr[x]["rows"]):
        info = by_matnr[matnr]
        is_conf = ("DJANGO" if matnr in configured_matnrs else "")
        desc = next(iter(info["desc"]), "")[:28]
        plants = ",".join(sorted(info["plants"]))[:10]
        print(f"  {matnr:<8} {is_conf:<7} {desc:<28} {info['rows']:<8} {len(info['lots']):<6} "
              f"{len(info['samples']):<9} {len(info['dates']):<7} {plants:<10}")

    # ===========================================================
    # 2) Compare avec config Django : MATNR oublies + MATNR morts
    # ===========================================================
    print("\n" + "=" * 80)
    print(" 2) CORRESPONDANCE Django <-> SAP")
    print("=" * 80)
    actif_sap = set(by_matnr.keys())
    actif_django = set(configured_matnrs.keys())

    print("\n  >> MATNR configures Django MAIS aucune donnee SAP en 60j :")
    morts = sorted(actif_django - actif_sap)
    if morts:
        for m in morts:
            print(f"     {m}  ({configured_matnrs[m]})")
    else:
        print("     (aucun)")

    print("\n  >> MATNR actifs SAP MAIS pas dans la config Django (potentiels oublis) :")
    oublis = sorted(actif_sap - actif_django)
    if oublis:
        for m in oublis:
            info = by_matnr[m]
            desc = next(iter(info["desc"]), "")
            print(f"     {m}  desc={desc!r}  {info['rows']} lignes, {len(info['lots'])} lots, {len(info['dates'])} jours")
    else:
        print("     (aucun)")

    # ===========================================================
    # 3) Coverage FQ par MATNR (configures + oublis) sur 60j
    # ===========================================================
    print("\n" + "=" * 80)
    print(" 3) COUVERTURE FQ1/FQ2/FQ3 PAR MATNR sur 60j (via I_MaterialSample)")
    print("=" * 80)
    print("    Fetch I_MaterialSample (60j)...")

    # On fetch I_MaterialSample par MATNR (configures + oublis pertinents)
    interesting_matnrs = sorted(actif_django | actif_sap)
    print(f"    Pour {len(interesting_matnrs)} MATNR distincts")

    coverage = defaultdict(set)  # (date, matnr) -> {q tags}
    text_per_matnr = defaultdict(Counter)
    nb_samples_per_matnr = defaultdict(int)

    for matnr in interesting_matnrs:
        f = (
            f"Material eq '{matnr}' "
            f"and MaterialSampleChangedOn ge datetime'{start}T00:00:00' "
            f"and MaterialSampleChangedOn le datetime'{today}T23:59:59'"
        )
        samples = fetch_paged(f"{SAMPLE_URL}/I_MaterialSample",
                              {"$filter": f, "$format": "json",
                               "sap-client": SAP_CLIENT,
                               "$orderby": "MaterialSampleChangedOn asc"},
                              batch=500, max_total=10000)
        nb_samples_per_matnr[matnr] = len(samples)
        for s in samples:
            base = parse_sap_date(s.get("MaterialSampleChangedOn"))
            if not base:
                continue
            h, mm, ss = parse_change_time(s.get("MaterialSampleChangeTime"))
            dt = base.replace(hour=h, minute=mm, second=ss)
            txt = (s.get("MaterialSampleText") or "").strip()
            text_per_matnr[matnr][txt] += 1
            m = PAT_F_QUART.search(txt)
            if not m:
                continue
            q = m.group(1)
            shift_d = dt.date()
            if q == "3" and dt.hour < 12:
                shift_d -= timedelta(days=1)
            coverage[(shift_d, matnr)].add(q)

    # Affichage par MATNR
    print(f"\n  {'MATNR':<8} {'Django':<10} {'Desc':<25} {'Tot smpls':<10} {'JoursF':<8} {'Q1':<6} {'Q2':<6} {'Q3':<6} {'Compl 3/3'}")
    for matnr in interesting_matnrs:
        days_with_f = sorted({d for d, m in coverage if m == matnr})
        n_q1 = sum(1 for d in days_with_f if "1" in coverage[(d, matnr)])
        n_q2 = sum(1 for d in days_with_f if "2" in coverage[(d, matnr)])
        n_q3 = sum(1 for d in days_with_f if "3" in coverage[(d, matnr)])
        n_complets = sum(1 for d in days_with_f if coverage[(d, matnr)] == {"1", "2", "3"})
        django = configured_matnrs.get(matnr, "")
        desc_set = by_matnr.get(matnr, {}).get("desc") or set()
        desc = next(iter(desc_set), "")[:25] if desc_set else ""
        print(f"  {matnr:<8} {django:<10} {desc:<25} {nb_samples_per_matnr.get(matnr,0):<10} "
              f"{len(days_with_f):<8} {n_q1:<6} {n_q2:<6} {n_q3:<6} {n_complets}/{len(days_with_f)}")

    # ===========================================================
    # 4) Pour les MATNR pertinents non configures, montrer les top textes
    # ===========================================================
    if oublis:
        print("\n" + "=" * 80)
        print(" 4) DETAIL DES MATNR ACTIFS NON-CONFIGURES (Top textes I_MaterialSample)")
        print("=" * 80)
        for matnr in oublis:
            samples_count = nb_samples_per_matnr.get(matnr, 0)
            if samples_count == 0:
                continue
            desc_set = by_matnr.get(matnr, {}).get("desc") or set()
            desc = next(iter(desc_set), "?")
            print(f"\n  MATNR={matnr}  desc={desc!r}  ({samples_count} samples)")
            top = text_per_matnr[matnr].most_common(10)
            for t, n in top:
                print(f"    x{n:<4}  {t!r}")


if __name__ == "__main__":
    main()
