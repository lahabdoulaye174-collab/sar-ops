"""
sap_audit_global.py
Audit global : croise les configurations Django (tous les tableaux) avec
l'inventaire SAP reel sur 60 jours pour produire :
  1) Mapping MATNR -> [tableau Django, app] (ou orphelin)
  2) Orphelins SAP (MATNR avec donnees mais aucune config)
  3) Configs Django mortes (MATNR sans donnee SAP)
  4) Couverture FQ par tableau
"""
import re
import requests
from collections import defaultdict, Counter
from datetime import datetime, timedelta
from requests.auth import HTTPBasicAuth

AUTH = HTTPBasicAuth("OPS", "Sar@S@lleC$2025")
BASE_URL = "http://srv-sap-prod.sar.sn:50000/sap/opu/odata/sap/Z_QM_SAMPLE_RESULTS_CDS"
SAMPLE_URL = "http://srv-sap-prod.sar.sn:50000/sap/opu/odata/sap/QM_SAMPLE_OBJPAG_SRV"
SAP_CLIENT = "100"
API_BASE = "http://10.113.255.74:8002"

PAT_F_QUART = re.compile(r"\bFQ([1-3])\b", re.IGNORECASE)


def parse_sap_date(s):
    if not s or "/Date(" not in str(s):
        return None
    ts = int(str(s).replace("/Date(", "").replace(")/", "")) / 1000
    return datetime.utcfromtimestamp(ts)


def fetch_paged(url, params, batch=500, max_total=50000):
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
            break
    return out


def main():
    today = datetime.utcnow().date()
    start = today - timedelta(days=60)
    print("=" * 85)
    print(f"  AUDIT GLOBAL Django <-> SAP — fenetre 60j ({start} -> {today})")
    print("=" * 85)

    # ------------------------------------------------------
    # 1) Pull TOUTES les configs Django (tous tableaux)
    # ------------------------------------------------------
    print("\n>>> Fetch /api/tags-ip21/ (sans filtre)...")
    try:
        r = requests.get(f"{API_BASE}/api/tags-ip21/", timeout=10)
        r.raise_for_status()
        all_cfgs = r.json()
    except Exception as e:
        print(f"  [!] {e}")
        return

    # On filtre les configs SAP (avec sap_matnr renseigne)
    sap_cfgs = [c for c in all_cfgs if c.get("source") == "sap" and (c.get("sap_matnr") or "").strip()]
    print(f"  {len(all_cfgs)} configs total, {len(sap_cfgs)} avec MATNR SAP renseigne\n")

    # Group by feuille_id
    by_feuille = defaultdict(list)
    for c in sap_cfgs:
        by_feuille[c["feuille_id"]].append(c)
    print("  Tableaux Django avec config SAP :")
    for fid, cfgs in sorted(by_feuille.items()):
        print(f"    {fid:<35} {len(cfgs)} config(s)")

    # MATNR -> [(feuille_id, app)]
    matnr_to_cfg = defaultdict(list)
    for c in sap_cfgs:
        matnr = (c["sap_matnr"] or "").strip()
        matnr_to_cfg[matnr].append((c["feuille_id"], c["field_key"]))

    # ------------------------------------------------------
    # 2) Inventaire SAP : tous les MATNR actifs sur 60j
    # ------------------------------------------------------
    print("\n>>> Fetch Z_QM_SAMPLE_RESULTS sur 60j (sans filtre MATNR)...")
    f_date = (
        f"ResultCreationDate ge datetime'{start}T00:00:00' "
        f"and ResultCreationDate le datetime'{today}T23:59:59'"
    )
    rows_all = fetch_paged(f"{BASE_URL}/Z_QM_SAMPLE_RESULTS",
                           {"$filter": f_date, "$format": "json",
                            "sap-client": SAP_CLIENT, "sap-language": "FR"},
                           batch=1000, max_total=50000)
    print(f"    {len(rows_all)} lignes recuperees")

    sap_matnr_info = defaultdict(lambda: {"desc": set(), "rows": 0, "lots": set(), "samples": set()})
    for r in rows_all:
        m = r.get("MaterialNumber")
        if not m:
            continue
        info = sap_matnr_info[m]
        info["rows"] += 1
        if r.get("MaterialDescription"):
            info["desc"].add(r["MaterialDescription"])
        if r.get("InspectionLot"):
            info["lots"].add(r["InspectionLot"])
        if r.get("SampleNumber"):
            info["samples"].add((r.get("InspectionLot"), r["SampleNumber"]))

    # ------------------------------------------------------
    # 3) Coverage FQ par MATNR (depuis I_MaterialSample)
    # ------------------------------------------------------
    print("\n>>> Fetch I_MaterialSample par MATNR pour coverage F-tags...")
    all_matnrs = sorted(set(matnr_to_cfg) | set(sap_matnr_info))
    fq_coverage = defaultdict(set)  # (date, matnr) -> {1,2,3}
    samples_per_matnr = defaultdict(int)
    for matnr in all_matnrs:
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
        samples_per_matnr[matnr] = len(samples)
        for s in samples:
            base = parse_sap_date(s.get("MaterialSampleChangedOn"))
            if not base:
                continue
            txt = (s.get("MaterialSampleText") or "").strip()
            m = PAT_F_QUART.search(txt)
            if not m:
                continue
            q = m.group(1)
            shift_d = base.date()
            if q == "3" and base.hour < 12:
                shift_d -= timedelta(days=1)
            fq_coverage[(shift_d, matnr)].add(q)

    # ------------------------------------------------------
    # 4) Tableau croise : MATNR | Description | Tableau Django | Smpls | F-coverage
    # ------------------------------------------------------
    print("\n" + "=" * 85)
    print(" TABLEAU CROISE : MATNR <-> Tableau Django <-> SAP")
    print("=" * 85)
    print(f"\n  {'MATNR':<6} {'Description SAP':<24} {'Smpls':<7} {'JoursF':<7} {'Q1':<4} {'Q2':<4} {'Q3':<4} {'Tableau Django -> app'}")

    fids = sorted({fid for cfgs in matnr_to_cfg.values() for (fid, _) in cfgs})
    for matnr in all_matnrs:
        sap_info = sap_matnr_info.get(matnr)
        if sap_info:
            desc = next(iter(sap_info["desc"]), "")[:24]
        else:
            desc = "(NO SAP DATA)"
        smpls = samples_per_matnr.get(matnr, 0)
        days_f = sorted({d for (d, m) in fq_coverage if m == matnr})
        n_q1 = sum(1 for d in days_f if "1" in fq_coverage[(d, matnr)])
        n_q2 = sum(1 for d in days_f if "2" in fq_coverage[(d, matnr)])
        n_q3 = sum(1 for d in days_f if "3" in fq_coverage[(d, matnr)])
        cfg_list = matnr_to_cfg.get(matnr, [])
        if cfg_list:
            cfg_str = " | ".join(f"{fid}:{app}" for fid, app in cfg_list)
        else:
            cfg_str = "(orphelin SAP)"
        print(f"  {matnr:<6} {desc:<24} {smpls:<7} {len(days_f):<7} "
              f"{n_q1:<4} {n_q2:<4} {n_q3:<4} {cfg_str}")

    # ------------------------------------------------------
    # 5) Sections de synthese
    # ------------------------------------------------------
    print("\n" + "=" * 85)
    print(" SYNTHESE")
    print("=" * 85)

    # 5.A configs Django MORTES (aucune donnee SAP en 60j)
    morts = [m for m in matnr_to_cfg if m not in sap_matnr_info]
    print(f"\n  >> Configs Django MORTES (MATNR sans aucune ligne SAP en 60j) : {len(morts)}")
    for m in sorted(morts):
        for fid, app in matnr_to_cfg[m]:
            print(f"     - {m}  {fid}:{app}")

    # 5.B Orphelins SAP (MATNR avec donnees mais sans config Django)
    orph = [m for m in sap_matnr_info if m not in matnr_to_cfg]
    print(f"\n  >> Orphelins SAP (MATNR actifs SAP mais aucun tableau Django) : {len(orph)}")
    for m in sorted(orph, key=lambda x: -sap_matnr_info[x]["rows"]):
        info = sap_matnr_info[m]
        desc = next(iter(info["desc"]), "")
        days_f = sorted({d for (d, mm) in fq_coverage if mm == m})
        n_q1 = sum(1 for d in days_f if "1" in fq_coverage[(d, m)])
        n_q2 = sum(1 for d in days_f if "2" in fq_coverage[(d, m)])
        n_q3 = sum(1 for d in days_f if "3" in fq_coverage[(d, m)])
        is_quart = "QUARTE!" if (n_q1 + n_q2 + n_q3) > 0 else "non quarte"
        print(f"     - {m}  {desc!r:<28}  {info['rows']} lignes, {len(info['lots'])} lots  "
              f"[F: Q1={n_q1} Q2={n_q2} Q3={n_q3}]  {is_quart}")

    # 5.C MATNR utilises plusieurs fois (entre tableaux)
    print(f"\n  >> MATNR utilises dans plusieurs tableaux (cross-feuille) :")
    cross = {m: cfgs for m, cfgs in matnr_to_cfg.items()
             if len({fid for fid, _ in cfgs}) > 1}
    if cross:
        for m, cfgs in sorted(cross.items()):
            tbls = sorted({f"{fid}:{app}" for fid, app in cfgs})
            print(f"     - {m}  {tbls}")
    else:
        print("     (aucun)")

    # 5.D MATNR utilise plusieurs fois dans le meme tableau (alias produit)
    print(f"\n  >> MATNR partages au sein du meme tableau (alias multi-produit) :")
    alias = {m: cfgs for m, cfgs in matnr_to_cfg.items()
             if len(cfgs) > 1 and len({fid for fid, _ in cfgs}) == 1}
    if alias:
        for m, cfgs in sorted(alias.items()):
            apps = sorted({app for _, app in cfgs})
            fid = cfgs[0][0]
            print(f"     - {m}  ({fid})  apps: {apps}")
    else:
        print("     (aucun)")


if __name__ == "__main__":
    main()
