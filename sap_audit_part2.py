"""
sap_audit_part2.py
1) Pour les 3 produits jamais mesures en F (1306 goDeTete, 1401 residuAtm,
   5003 essenceTotale), regarder ce que SAP a REELLEMENT dans I_MaterialSample
   ET dans Z_QM_SAMPLE_RESULTS sur 30 jours.
2) Pour les doublons 24/04 et 09/05, sortir le detail brut (heures, inspecteurs,
   valeurs mesurees) pour comprendre le pattern.
"""
import re
import requests
from collections import defaultdict
from datetime import datetime, timedelta
from requests.auth import HTTPBasicAuth

AUTH = HTTPBasicAuth("OPS", "Sar@S@lleC$2025")
BASE_URL = "http://srv-sap-prod.sar.sn:50000/sap/opu/odata/sap/Z_QM_SAMPLE_RESULTS_CDS"
SAMPLE_URL = "http://srv-sap-prod.sar.sn:50000/sap/opu/odata/sap/QM_SAMPLE_OBJPAG_SRV"
SAP_CLIENT = "100"

PAT_F_QUART = re.compile(r"\bFQ([1-3])\b", re.IGNORECASE)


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


def fetch_paged(url, params, batch=500, max_total=10000):
    out = []
    skip = 0
    while True:
        p = dict(params)
        p["$top"] = batch
        p["$skip"] = skip
        r = requests.get(url, auth=AUTH, headers={"Accept": "application/json"},
                         params=p, timeout=60)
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
    start = today - timedelta(days=30)

    # =====================================================================
    # PARTIE 1 : Que dit SAP pour les 3 produits "morts" ?
    # =====================================================================
    print("=" * 75)
    print(" PARTIE 1 — Audit des 3 produits sans F-tag")
    print("=" * 75)

    SUSPECT_MATNRS = {
        "1306": "goDeTete",
        "1401": "residuAtm",
        "5003": "essenceTotale",
    }

    for matnr, label in SUSPECT_MATNRS.items():
        print(f"\n{'─' * 75}")
        print(f"  MATNR={matnr}  ({label})")
        print(f"{'─' * 75}")

        # 1.A Z_QM_SAMPLE_RESULTS : volume sur 30j
        f1 = (
            f"MaterialNumber eq '{matnr}' "
            f"and ResultCreationDate ge datetime'{start}T00:00:00' "
            f"and ResultCreationDate le datetime'{today}T23:59:59'"
        )
        rows = fetch_paged(f"{BASE_URL}/Z_QM_SAMPLE_RESULTS",
                           {"$filter": f1, "$format": "json", "sap-client": SAP_CLIENT})
        lots = sorted({r.get("InspectionLot") for r in rows})
        samples = sorted({(r.get("InspectionLot"), r.get("SampleNumber")) for r in rows})
        descs = sorted({r.get("MaterialDescription") for r in rows})
        chars = sorted({r.get("CharacteristicText") for r in rows if r.get("CharacteristicText")})
        print(f"  Z_QM_SAMPLE_RESULTS sur 30j : {len(rows)} lignes")
        print(f"    Description(s) : {descs}")
        print(f"    Lots distincts : {len(lots)}  ({lots[:5]}{'...' if len(lots)>5 else ''})")
        print(f"    Samples distincts : {len(samples)}")
        print(f"    Caracteristiques : {len(chars)}  ({chars[:5]}{'...' if len(chars)>5 else ''})")
        if rows:
            # Premiere et derniere date
            dates = []
            for r in rows:
                d = parse_sap_date(r.get("ResultCreationDate"))
                if d:
                    dates.append(d.date())
            if dates:
                print(f"    Plage : {min(dates)} -> {max(dates)}")

        # 1.B I_MaterialSample : volume + textes uniques
        f2 = (
            f"Material eq '{matnr}' "
            f"and MaterialSampleChangedOn ge datetime'{start}T00:00:00' "
            f"and MaterialSampleChangedOn le datetime'{today}T23:59:59'"
        )
        ms_rows = fetch_paged(f"{SAMPLE_URL}/I_MaterialSample",
                              {"$filter": f2, "$format": "json", "sap-client": SAP_CLIENT})
        print(f"  I_MaterialSample sur 30j : {len(ms_rows)} samples")
        if ms_rows:
            texts = [(s.get("MaterialSampleText") or "").strip() for s in ms_rows]
            from collections import Counter
            text_counts = Counter(texts)
            print(f"    Textes uniques :")
            for t, n in text_counts.most_common(20):
                print(f"      x{n:<4}  {t!r}")

    # =====================================================================
    # PARTIE 2 : Detail forensique des doublons 24/04 et 09/05
    # =====================================================================
    print()
    print("=" * 75)
    print(" PARTIE 2 — Detail forensique des doublons")
    print("=" * 75)

    DOUBLON_DATES = ["2026-04-24", "2026-05-09"]
    MAIN_PRODUITS = {
        "1200": "essenceLeger",
        "1203": "naphta",
        "1304": "kerosene",
        "5005": "residuSv",
        "5016": "goTotal",
    }

    for ddate in DOUBLON_DATES:
        print(f"\n{'═' * 75}")
        print(f"  JOUR DOUBLON : {ddate}")
        print(f"{'═' * 75}")

        # Pour chaque produit, fetch les samples I_MaterialSample sur (D-1, D+1)
        d_dt = datetime.strptime(ddate, "%Y-%m-%d").date()
        d_minus_1 = (d_dt - timedelta(days=1)).isoformat()
        d_plus_1 = (d_dt + timedelta(days=1)).isoformat()

        for matnr, label in MAIN_PRODUITS.items():
            print(f"\n  {label} (MATNR={matnr}) — samples ChangedOn dans [{d_minus_1}, {d_plus_1}]")
            f = (
                f"Material eq '{matnr}' "
                f"and MaterialSampleChangedOn ge datetime'{d_minus_1}T00:00:00' "
                f"and MaterialSampleChangedOn le datetime'{d_plus_1}T23:59:59'"
            )
            samples = fetch_paged(f"{SAMPLE_URL}/I_MaterialSample",
                                  {"$filter": f, "$format": "json",
                                   "sap-client": SAP_CLIENT,
                                   "$orderby": "MaterialSampleChangedOn asc, MaterialSampleChangeTime asc"})
            for s in samples:
                base = parse_sap_date(s.get("MaterialSampleChangedOn"))
                if not base:
                    continue
                h, mm, ss = parse_change_time(s.get("MaterialSampleChangeTime"))
                dt = base.replace(hour=h, minute=mm, second=ss)
                by = s.get("MaterialSampleChangedBy")
                ms = s.get("MaterialSample")
                txt = (s.get("MaterialSampleText") or "").strip()
                tag_match = PAT_F_QUART.search(txt)
                tag = tag_match.group(0).upper() if tag_match else "-"
                # Marquer les samples du jour D
                marker = "  >>" if dt.date() == d_dt else "    "
                print(f"  {marker} {dt.isoformat()}  by={by}  MS={ms}  tag={tag:<4}  txt={txt!r}")

        # Pour le jour D, comparer ce qu'on a en Z_QM
        print(f"\n  -- Z_QM_SAMPLE_RESULTS le {ddate} (par produit, top 5 lignes par MATNR) --")
        for matnr, label in MAIN_PRODUITS.items():
            f3 = (
                f"MaterialNumber eq '{matnr}' "
                f"and ResultCreationDate eq datetime'{ddate}T00:00:00'"
            )
            rows = fetch_paged(f"{BASE_URL}/Z_QM_SAMPLE_RESULTS",
                               {"$filter": f3, "$format": "json", "sap-client": SAP_CLIENT})
            distinct_sn = sorted({r.get("SampleNumber") for r in rows})
            print(f"  {label} : {len(rows)} lignes, samples Z_QM : {distinct_sn}")


if __name__ == "__main__":
    main()
