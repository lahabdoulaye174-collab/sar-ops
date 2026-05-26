"""
sap_audit_30j.py
Audit forensique sur 30 jours du flux SAP labo, pour comprendre :
  1) volume et cadence (samples/jour, par produit)
  2) inventaire des tags MaterialSampleText (FQ*, Q*, autres)
  3) couverture des quarts (Q1/Q2/Q3 saisis chaque jour, par produit)
  4) distribution horaire de saisie de FQ1/FQ2/FQ3 (validation regle 12h)
  5) coherence : doublons, manquants, retards de saisie
  6) inspecteurs : qui saisit quoi, quand
  7) anomalies : tags inconnus, fenetres vides, gros retards
"""
import re
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timedelta

import requests
from requests.auth import HTTPBasicAuth

AUTH = HTTPBasicAuth("OPS", "Sar@S@lleC$2025")
BASE_URL = "http://srv-sap-prod.sar.sn:50000/sap/opu/odata/sap/Z_QM_SAMPLE_RESULTS_CDS"
SAMPLE_URL = "http://srv-sap-prod.sar.sn:50000/sap/opu/odata/sap/QM_SAMPLE_OBJPAG_SRV"
SAP_CLIENT = "100"
ENTITY = "Z_QM_SAMPLE_RESULTS"

# Produits configures (recuperes depuis API Django)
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
        configs = r.json()
        out = []
        for cfg in configs:
            if cfg.get("feuille_id") != FEUILLE_ID or cfg.get("source") != "sap":
                continue
            matnr = (cfg.get("sap_matnr") or "").strip()
            if not matnr:
                continue
            out.append({
                "app": cfg["field_key"],
                "matnr": matnr,
                "plant": (cfg.get("sap_plant") or "").strip(),
            })
        return out
    except Exception as e:
        print(f"[!] Impossible de charger produits Django: {e}")
        return []


def fetch_paged(url, params, batch=500, max_total=10000):
    """Pagination simple OData."""
    out = []
    skip = 0
    while True:
        p = dict(params)
        p["$top"] = batch
        p["$skip"] = skip
        r = requests.get(url, auth=AUTH, headers={"Accept": "application/json"},
                         params=p, timeout=60)
        if r.status_code != 200:
            print(f"[!] {r.status_code}: {r.text[:200]}")
            break
        rows = r.json().get("d", {}).get("results", [])
        out.extend(rows)
        if len(rows) < batch:
            break
        skip += batch
        if skip >= max_total:
            print(f"[!] limite {max_total} atteinte")
            break
    return out


def main():
    print("=" * 75)
    print("  AUDIT SAP LABO — 30 derniers jours")
    print("=" * 75)

    today = datetime.utcnow().date()
    start = today - timedelta(days=30)

    produits = load_produits()
    matnrs = sorted({p["matnr"] for p in produits})
    print(f"\nProduits configures Django : {len(produits)} ({matnrs})")
    print(f"Fenetre : {start} -> {today}\n")

    # ---------------------------------------------------------
    # 1. Fetch I_MaterialSample sur la fenetre, pour tous les MATNRs configures
    # ---------------------------------------------------------
    print(">>> Fetch I_MaterialSample (30j, tous les MATNR configures) ...")
    all_samples = []
    for matnr in matnrs:
        f = (
            f"Material eq '{matnr}' "
            f"and MaterialSampleChangedOn ge datetime'{start}T00:00:00' "
            f"and MaterialSampleChangedOn le datetime'{today}T23:59:59'"
        )
        rows = fetch_paged(f"{SAMPLE_URL}/I_MaterialSample",
                           {"$filter": f, "$format": "json", "sap-client": SAP_CLIENT,
                            "$orderby": "MaterialSampleChangedOn asc"},
                           batch=500, max_total=20000)
        for s in rows:
            base = parse_sap_date(s.get("MaterialSampleChangedOn"))
            if base is None:
                continue
            h, mm, ss = parse_change_time(s.get("MaterialSampleChangeTime"))
            all_samples.append({
                "matnr": matnr,
                "lot": s.get("InspectionLot") or "",
                "ms": s.get("MaterialSample") or "",
                "text": (s.get("MaterialSampleText") or "").strip(),
                "by": s.get("MaterialSampleChangedBy") or "",
                "dt": base.replace(hour=h, minute=mm, second=ss),
            })
    print(f"    {len(all_samples)} samples au total")

    # ---------------------------------------------------------
    # 2. Inventaire tags FQ/Q + texts inconnus
    # ---------------------------------------------------------
    print("\n" + "=" * 75)
    print(" 1) INVENTAIRE DES TAGS DANS MaterialSampleText")
    print("=" * 75)
    f_tags = Counter()
    q_bare_tags = Counter()
    no_tag = []
    for s in all_samples:
        t = s["text"]
        m = PAT_F_QUART.search(t)
        if m:
            f_tags[m.group(0).upper()] += 1
        else:
            m2 = PAT_BARE_QUART.search(t)
            if m2:
                q_bare_tags[m2.group(0).upper()] += 1
            else:
                no_tag.append(t)
    total = len(all_samples)
    print(f"\n  Tags F (analyse principale) : {sum(f_tags.values())} samples ({sum(f_tags.values())/total*100:.1f}%)")
    for t, n in sorted(f_tags.items()):
        print(f"    {t:<6} x{n}")
    print(f"\n  Tags Q-bare (controles)     : {sum(q_bare_tags.values())} samples ({sum(q_bare_tags.values())/total*100:.1f}%)")
    for t, n in sorted(q_bare_tags.items()):
        print(f"    {t:<6} x{n}")
    print(f"\n  Aucun tag Q/FQ              : {len(no_tag)} samples ({len(no_tag)/total*100:.1f}%)")
    no_tag_counts = Counter(no_tag)
    for t, n in no_tag_counts.most_common(15):
        print(f"    {t!r:<35} x{n}")

    # ---------------------------------------------------------
    # 3. Couverture quarts par jour et par produit
    # ---------------------------------------------------------
    print("\n" + "=" * 75)
    print(" 2) COUVERTURE QUARTS (FQ1/FQ2/FQ3) PAR JOUR ET PAR PRODUIT")
    print("=" * 75)
    # cle : (date, matnr) -> set de creneaux Q presents (1/2/3)
    coverage = defaultdict(set)
    by_matnr = defaultdict(list)
    for s in all_samples:
        m = PAT_F_QUART.search(s["text"])
        if not m:
            continue
        q = m.group(1)
        # shift_date : Q3 saisi avant 12h -> J-1
        shift_d = s["dt"].date()
        if q == "3" and s["dt"].hour < 12:
            shift_d = shift_d - timedelta(days=1)
        coverage[(shift_d, s["matnr"])].add(q)
        by_matnr[s["matnr"]].append((shift_d, q, s["dt"], s["text"]))

    print(f"\n  {'MATNR':<8} {'Total jrs':<10} {'Q1':<6} {'Q2':<6} {'Q3':<6} {'Complets (3/3)':<15} {'Moyens'}")
    matnr_to_app = {p["matnr"]: p["app"] for p in produits}
    for matnr in matnrs:
        days = sorted({d for d, m in coverage if m == matnr})
        if not days:
            print(f"  {matnr:<8} 0 jours - aucune mesure F")
            continue
        n_q1 = sum(1 for d in days if "1" in coverage[(d, matnr)])
        n_q2 = sum(1 for d in days if "2" in coverage[(d, matnr)])
        n_q3 = sum(1 for d in days if "3" in coverage[(d, matnr)])
        n_complets = sum(1 for d in days if coverage[(d, matnr)] == {"1", "2", "3"})
        avg_per_day = (n_q1 + n_q2 + n_q3) / len(days)
        app = matnr_to_app.get(matnr, "")
        print(f"  {matnr:<8} {len(days):<10} {n_q1:<6} {n_q2:<6} {n_q3:<6} {n_complets}/{len(days):<13} {avg_per_day:.2f}/j  ({app})")

    # ---------------------------------------------------------
    # 4. Distribution horaire de FQ1/FQ2/FQ3
    # ---------------------------------------------------------
    print("\n" + "=" * 75)
    print(" 3) DISTRIBUTION HORAIRE DE SAISIE FQn")
    print("=" * 75)
    hours_per_q = defaultdict(list)
    for s in all_samples:
        m = PAT_F_QUART.search(s["text"])
        if not m:
            continue
        q = m.group(1)
        hours_per_q[q].append(s["dt"].hour + s["dt"].minute / 60.0)
    for q in ("1", "2", "3"):
        h = hours_per_q.get(q, [])
        if not h:
            continue
        n = len(h)
        med = statistics.median(h)
        mn, mx = min(h), max(h)
        p25 = sorted(h)[n // 4] if n >= 4 else mn
        p75 = sorted(h)[3 * n // 4] if n >= 4 else mx
        print(f"\n  FQ{q} ({n} samples) :")
        print(f"    Min={mn:5.2f}h  P25={p25:5.2f}h  Mediane={med:5.2f}h  P75={p75:5.2f}h  Max={mx:5.2f}h")
        # Histogramme par tranches de 4h
        bins = Counter()
        for v in h:
            bins[int(v // 4) * 4] += 1
        for b in sorted(bins):
            bar = "#" * int(bins[b] * 40 / n)
            print(f"      [{b:02d}h-{b+4:02d}h]  {bins[b]:3d}  {bar}")

    # ---------------------------------------------------------
    # 5. Validation regle "FQ3 < 12h => J-1"
    # ---------------------------------------------------------
    print("\n" + "=" * 75)
    print(" 4) VALIDATION REGLE FQ3 < 12h => J-1")
    print("=" * 75)
    fq3_before12 = 0
    fq3_after12 = 0
    for s in all_samples:
        m = PAT_F_QUART.search(s["text"])
        if m and m.group(1) == "3":
            if s["dt"].hour < 12:
                fq3_before12 += 1
            else:
                fq3_after12 += 1
    total_fq3 = fq3_before12 + fq3_after12
    if total_fq3:
        print(f"\n  FQ3 saisis avant 12h : {fq3_before12} ({fq3_before12/total_fq3*100:.1f}%)  -> shift = J-1")
        print(f"  FQ3 saisis apres 12h : {fq3_after12} ({fq3_after12/total_fq3*100:.1f}%)  -> shift = J")
    else:
        print("  Aucun FQ3 trouve")

    # ---------------------------------------------------------
    # 6. Retards de saisie : delai entre quart et saisie
    # ---------------------------------------------------------
    print("\n" + "=" * 75)
    print(" 5) DELAI ENTRE QUART ET SAISIE")
    print("=" * 75)
    # Hypothese : Q1 quart commence a 06h, Q2 a 14h, Q3 a 22h
    Q_START = {"1": 6, "2": 14, "3": 22}
    delays_per_q = defaultdict(list)
    for s in all_samples:
        m = PAT_F_QUART.search(s["text"])
        if not m:
            continue
        q = m.group(1)
        # shift date deja calculee comme avant
        shift_d = s["dt"].date()
        if q == "3" and s["dt"].hour < 12:
            shift_d = shift_d - timedelta(days=1)
        # debut theorique du quart
        start_dt = datetime.combine(shift_d, datetime.min.time()).replace(hour=Q_START[q])
        delay_h = (s["dt"] - start_dt).total_seconds() / 3600
        if 0 <= delay_h <= 48:  # filtre les valeurs aberrantes
            delays_per_q[q].append(delay_h)
    for q in ("1", "2", "3"):
        d = delays_per_q.get(q, [])
        if not d:
            continue
        n = len(d)
        med = statistics.median(d)
        avg = statistics.mean(d)
        print(f"  FQ{q} ({n} samples) : delai mediane={med:.1f}h, moyenne={avg:.1f}h, min={min(d):.1f}h, max={max(d):.1f}h")

    # ---------------------------------------------------------
    # 7. Inspecteurs
    # ---------------------------------------------------------
    print("\n" + "=" * 75)
    print(" 6) INSPECTEURS (qui saisit, quand)")
    print("=" * 75)
    by_insp = defaultdict(Counter)
    for s in all_samples:
        if not s["by"]:
            continue
        m = PAT_F_QUART.search(s["text"])
        tag = m.group(0).upper() if m else "(no F-tag)"
        by_insp[s["by"]][tag] += 1
    print(f"\n  {len(by_insp)} inspecteurs ont saisi en 30j :")
    for insp, tags in sorted(by_insp.items(), key=lambda x: -sum(x[1].values())):
        total = sum(tags.values())
        top_tags = ", ".join(f"{t}={n}" for t, n in tags.most_common(5))
        print(f"    {insp:<8} ({total:>4} samples)  {top_tags}")

    # ---------------------------------------------------------
    # 8. Anomalies : jours sans aucun FQn pour un produit, doublons
    # ---------------------------------------------------------
    print("\n" + "=" * 75)
    print(" 7) ANOMALIES")
    print("=" * 75)
    # Jours dans la fenetre -1 (excluant aujourd'hui car incomplet)
    days_window = [(start + timedelta(days=i)) for i in range(31) if (start + timedelta(days=i)) < today]
    print(f"\n  >> Jours sans aucun FQn (par produit) sur {len(days_window)} jours :")
    for matnr in matnrs:
        sans = [d for d in days_window if not any((d, matnr) in coverage and coverage[(d, matnr)] for _ in [0])]
        # Simple : pas de F-tag du tout pour ce jour
        sans = [d for d in days_window if not coverage.get((d, matnr))]
        if sans and len(sans) < len(days_window):
            print(f"    {matnr} : {len(sans)} jours sans aucun FQn  ({matnr_to_app.get(matnr,'')})")
            for d in sans[:5]:
                print(f"        - {d}")
            if len(sans) > 5:
                print(f"        + {len(sans)-5} autres")

    print(f"\n  >> Doublons (meme jour + meme produit + meme F-tag, plus d'1 sample) :")
    dup = defaultdict(list)
    for matnr, entries in by_matnr.items():
        seen = defaultdict(list)
        for shift_d, q, dt, text in entries:
            seen[(shift_d, q)].append((dt, text))
        for (shift_d, q), occ in seen.items():
            if len(occ) > 1:
                dup[(matnr, shift_d, q)] = occ
    if dup:
        for (matnr, d, q), occ in sorted(dup.items())[:10]:
            print(f"    {matnr} {d} FQ{q} : {len(occ)} occurrences")
            for dt, t in occ:
                print(f"        - {dt.isoformat()} : {t!r}")
    else:
        print("    Aucun doublon detecte (1 sample par F-tag par jour par produit, ideal)")


if __name__ == "__main__":
    main()
