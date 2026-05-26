"""
sap_check_quarts.py
Sonde SAP elargie : recherche TOUT pattern contenant 'Q' suivi de chiffres
(Q1, NQ1, FQ1, KQ2, GQ3, etc.) dans TOUS les champs textuels exposes,
plus liste exhaustive des valeurs distinctes des champs textes courts.
"""
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta

import requests
from requests.auth import HTTPBasicAuth

BASE_URL = "http://srv-sap-prod.sar.sn:50000/sap/opu/odata/sap/Z_QM_SAMPLE_RESULTS_CDS"
SAP_USER = "OPS"
SAP_PASS = "Sar@S@lleC$2025"
SAP_CLIENT = "100"
ENTITY = "Z_QM_SAMPLE_RESULTS"
AUTH = HTTPBasicAuth(SAP_USER, SAP_PASS)

# Patterns d'interet (de plus strict a plus large)
PAT_BARE_Q = re.compile(r"\bQ([1-9])\b", re.IGNORECASE)               # Q1, Q2, Q3
PAT_PREFIX_Q = re.compile(r"\b([A-Z]{1,4})Q([1-9])\b", re.IGNORECASE) # NQ1, FQ2, etc.
PAT_ANY_Q_DIGIT = re.compile(r"Q[0-9]", re.IGNORECASE)                # tout Q+chiffre (large)


def get_csrf():
    r = requests.get(
        f"{BASE_URL}/$metadata",
        auth=AUTH,
        headers={"X-CSRF-Token": "Fetch", "Accept": "application/xml"},
        params={"sap-client": SAP_CLIENT},
        timeout=15,
    )
    r.raise_for_status()
    return r.headers.get("X-CSRF-Token"), r.cookies


def fetch_recent(token, cookies, days_back=90, top=5000):
    end = datetime.utcnow().date()
    start = end - timedelta(days=days_back)
    f = (
        f"ResultCreationDate ge datetime'{start.isoformat()}T00:00:00' "
        f"and ResultCreationDate le datetime'{end.isoformat()}T23:59:59'"
    )
    params = {
        "$filter": f,
        "$format": "json",
        "$top": top,
        "sap-client": SAP_CLIENT,
        "sap-language": "FR",
    }
    r = requests.get(
        f"{BASE_URL}/{ENTITY}",
        auth=AUTH,
        headers={"Accept": "application/json", "X-CSRF-Token": token},
        cookies=cookies,
        params=params,
        timeout=120,
    )
    r.raise_for_status()
    return r.json().get("d", {}).get("results", [])


def main():
    print("Connexion SAP ...")
    try:
        token, cookies = get_csrf()
    except Exception as e:
        print(f"  ECHEC connexion : {e}")
        sys.exit(1)

    print("OK. Recuperation des 90 derniers jours (max 5000 lignes) ...")
    try:
        rows = fetch_recent(token, cookies, days_back=90, top=5000)
    except Exception as e:
        print(f"  ECHEC fetch : {e}")
        sys.exit(1)

    if not rows:
        print("  Aucune ligne retournee.")
        sys.exit(0)

    print(f"  {len(rows)} lignes recuperees\n")
    fields = [k for k in rows[0].keys() if k != "__metadata"]

    # ---------- 1. Recherche tout pattern Q + chiffre ----------
    print("=" * 70)
    print("1) RECHERCHE LARGE : tout Q suivi d'un chiffre, dans n'importe quel champ")
    print("=" * 70)

    matches_per_field = defaultdict(Counter)
    examples_per_field = defaultdict(list)

    for r in rows:
        for field, val in r.items():
            if field == "__metadata" or val is None:
                continue
            sval = str(val)
            for m in PAT_ANY_Q_DIGIT.finditer(sval):
                # On capture aussi le contexte autour pour reperer le prefixe
                start = max(0, m.start() - 4)
                end = min(len(sval), m.end() + 4)
                ctx = sval[start:end]
                matches_per_field[field][ctx.upper()] += 1
                if len(examples_per_field[field]) < 8:
                    examples_per_field[field].append(sval)

    if not matches_per_field:
        print("  AUCUN champ ne contient 'Q' suivi d'un chiffre.")
    else:
        for field, counts in matches_per_field.items():
            total = sum(counts.values())
            print(f"\n  -> Champ '{field}' : {total} occurrences")
            print(f"     Contextes (autour du match) :")
            for ctx, n in counts.most_common(20):
                print(f"       {ctx!r:<25}  x{n}")
            print(f"     Quelques valeurs entieres :")
            for ex in examples_per_field[field][:5]:
                print(f"       - {ex[:160]}")

    # ---------- 2. Liste des CharacteristicText distincts ----------
    print("\n" + "=" * 70)
    print("2) TOUS les CharacteristicText distincts (90 derniers jours)")
    print("=" * 70)
    ct = Counter(r.get("CharacteristicText") or "" for r in rows)
    print(f"  {len(ct)} valeurs distinctes")
    for v, n in sorted(ct.items()):
        print(f"  x{n:<5}  {v}")

    # ---------- 3. Liste des MaterialShortText distincts ----------
    print("\n" + "=" * 70)
    print("3) TOUS les MaterialShortText distincts (90 derniers jours)")
    print("=" * 70)
    mst = Counter(r.get("MaterialShortText") or "" for r in rows)
    print(f"  {len(mst)} valeurs distinctes")
    for v, n in sorted(mst.items()):
        print(f"  x{n:<5}  {v}")

    # ---------- 4. Liste des MaterialDescription distincts ----------
    print("\n" + "=" * 70)
    print("4) TOUS les MaterialDescription distincts (90 derniers jours)")
    print("=" * 70)
    md = Counter(r.get("MaterialDescription") or "" for r in rows)
    print(f"  {len(md)} valeurs distinctes")
    for v, n in sorted(md.items()):
        print(f"  x{n:<5}  {v}")

    # ---------- 5. ProcessingStatus et InspectionStock distincts ----------
    print("\n" + "=" * 70)
    print("5) ProcessingStatus / InspectionStock / Inspector distincts")
    print("=" * 70)
    for fname in ("ProcessingStatus", "InspectionStock", "Inspector"):
        c = Counter(r.get(fname) or "" for r in rows)
        print(f"\n  {fname} ({len(c)} valeurs distinctes) :")
        for v, n in c.most_common(20):
            print(f"    x{n:<5}  {v!r}")


if __name__ == "__main__":
    main()
