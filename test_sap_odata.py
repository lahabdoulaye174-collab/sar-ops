"""
test_sap_odata.py — Test du service OData SAP Z_QM_SAMPLE_RESULTS_CDS
Affiche les donnees brutes retournees pour un filtre de base.

Usage :
    python test_sap_odata.py
"""

import json
import requests
from requests.auth import HTTPBasicAuth

# ── Config SAP ──────────────────────────────────────────────────────────────
SAP_IP     = "10.113.255.43"
SAP_USER   = "Qual_1"
SAP_PASSWD = "Sar@2025"
SAP_CLIENT = "600"

BASE_PATH  = "/sap/opu/odata/sap/Z_QM_SAMPLE_RESULTS_CDS/Z_QM_SAMPLE_RESULTS"

# Ports SAP courants a tester
PORTS_A_TESTER = [
    ("https", 50443),
    ("http",  50000),
    ("http",  8000),
    ("http",  8100),
    ("http",  8080),
    ("https", 44300),
    ("https", 443),
]

auth    = HTTPBasicAuth(SAP_USER, SAP_PASSWD)

# ── Etape 0 : trouver le bon port ────────────────────────────────────────────
def find_port():
    print("\n=== RECHERCHE DU PORT ACTIF ===")
    for scheme, port in PORTS_A_TESTER:
        url = f"{scheme}://{SAP_IP}:{port}/sap/opu/odata/sap/"
        try:
            r = requests.get(url, auth=auth,
                             headers={"sap-client": SAP_CLIENT},
                             timeout=5, verify=False)
            print(f"  [{scheme}:{port}] -> HTTP {r.status_code}  *** ACCESSIBLE ***")
            return f"{scheme}://{SAP_IP}:{port}"
        except requests.exceptions.ConnectionError:
            print(f"  [{scheme}:{port}] -> connexion refusee")
        except requests.exceptions.Timeout:
            print(f"  [{scheme}:{port}] -> timeout")
        except Exception as e:
            print(f"  [{scheme}:{port}] -> {e}")
    return None

# ── Etape 1 : metadata (liste des champs disponibles) ───────────────────────
def fetch_metadata(SAP_HOST):
    print("\n=== METADATA ($metadata) ===")
    url = f"{SAP_HOST}/sap/opu/odata/sap/Z_QM_SAMPLE_RESULTS_CDS/$metadata"
    try:
        r = requests.get(url, auth=auth,
                         headers={"sap-client": SAP_CLIENT},
                         params={"sap-client": SAP_CLIENT},
                         timeout=15, verify=False)
        print(f"Status : {r.status_code}")
        if r.status_code == 200:
            # Extraire les noms de proprietes depuis le XML
            import re
            props = re.findall(r'Name="(\w+)".*?Type="Edm\.', r.text)
            props_uniques = list(dict.fromkeys(props))
            print(f"Champs trouves ({len(props_uniques)}) :")
            for p in props_uniques:
                print(f"  - {p}")
        else:
            print(r.text[:500])
    except Exception as e:
        print(f"Erreur : {e}")

# ── Etape 2 : premier enregistrement brut ───────────────────────────────────
def fetch_top1(SAP_HOST):
    print("\n=== PREMIER ENREGISTREMENT ($top=1) ===")
    url = f"{SAP_HOST}{BASE_PATH}"
    headers = {"sap-client": SAP_CLIENT, "Accept": "application/json"}
    params = {"$top": "1", "$format": "json", "sap-client": SAP_CLIENT}
    try:
        r = requests.get(url, auth=auth, headers=headers, params=params, timeout=15, verify=False)
        print(f"Status : {r.status_code}")
        if r.status_code == 200:
            data = r.json()
            results = data.get("d", {}).get("results", [])
            if results:
                print(f"Cles disponibles : {list(results[0].keys())}")
                print("\nValeurs :")
                print(json.dumps(results[0], indent=2, ensure_ascii=False))
            else:
                print("Aucun resultat.")
                print(json.dumps(data, indent=2, ensure_ascii=False))
        else:
            print(r.text[:1000])
    except Exception as e:
        print(f"Erreur : {e}")

# ── Etape 3 : filtre RAFF sur une journee recente ───────────────────────────
def fetch_filtered(SAP_HOST):
    print("\n=== FILTRE Plant=RAFF | Date 2026-01-01 → 2026-04-16 | Material=200 ===")
    url = f"{SAP_HOST}{BASE_PATH}"
    headers = {"sap-client": SAP_CLIENT, "Accept": "application/json"}
    params = {
        "$filter": "Plant eq 'RAFF' and InspectionLotDate ge datetime'2026-01-01T00:00:00' and InspectionLotDate le datetime'2026-04-16T00:00:00' and MaterialNumber eq '200'",
        "$top":    "5",
        "$format": "json",
        "sap-client": SAP_CLIENT,
    }
    try:
        r = requests.get(url, auth=auth, headers=headers, params=params, timeout=15, verify=False)
        print(f"Status : {r.status_code}")
        if r.status_code == 200:
            data    = r.json()
            results = data.get("d", {}).get("results", [])
            print(f"{len(results)} enregistrement(s) retourne(s)")
            for i, rec in enumerate(results):
                print(f"\n--- Enregistrement {i+1} ---")
                print(json.dumps(rec, indent=2, ensure_ascii=False))
        else:
            print(r.text[:1000])
    except Exception as e:
        print(f"Erreur : {e}")

# ── Main ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    print("=" * 55)
    print("  Test OData SAP — Z_QM_SAMPLE_RESULTS_CDS")
    print(f"  Serveur : {SAP_IP}")
    print(f"  User    : {SAP_USER} | Client : {SAP_CLIENT}")
    print("=" * 55)

    sap_host = find_port()
    if not sap_host:
        print("\nAucun port accessible. Verifiez le reseau ou demandez le bon port a l equipe SAP.")
    else:
        print(f"\nPort actif : {sap_host}")
        fetch_metadata(sap_host)
        fetch_top1(sap_host)
        fetch_filtered(sap_host)

    print("\n" + "=" * 55)
    print("  Termine.")
    print("=" * 55)
