import requests
from requests.auth import HTTPBasicAut
import json

BASE_URL = "http://srv-sap-prod.sar.sn:50000/sap/opu/odata/sap/Z_QM_SAMPLE_RESULTS_CDS"

SAP_USER = "OPS"
SAP_PASS = "Sar@S@lleC$2025"
SAP_CLIENT = "100"

def get_csrf_token():
    headers = {
        "X-CSRF-Token": "Fetch",
        "Accept": "application/json"
    }
    response = requests.get(
        f"{BASE_URL}/$metadata",
        auth=HTTPBasicAuth(SAP_USER, SAP_PASS),
        headers=headers,
        params={"sap-client": SAP_CLIENT}
    )
    return response.headers.get("X-CSRF-Token"), response.cookies

def inspect_metadata():
    """Affiche le $metadata brut pour voir tous les champs disponibles"""
    print("=" * 60)
    print(">>> METADATA (champs disponibles dans l'entité)")
    print("=" * 60)
    response = requests.get(
        f"{BASE_URL}/$metadata",
        auth=HTTPBasicAuth(SAP_USER, SAP_PASS),
        params={"sap-client": SAP_CLIENT}
    )
    print(f"Status metadata : {response.status_code}")
    if response.status_code == 200:
        print(response.text[:5000])
    else:
        print(f"Erreur metadata : {response.text[:300]}")

def get_all_columns(top=3):
    """Récupère quelques lignes et affiche TOUTES les colonnes retournées"""
    print("\n" + "=" * 60)
    print(f">>> DONNÉES RÉELLES — top {top} lignes, toutes colonnes")
    print("=" * 60)

    token, cookies = get_csrf_token()

    headers = {
        "Accept": "application/json",
        "X-CSRF-Token": token
    }
    params = {
        "$top": top,
        "$format": "json",
        "sap-client": SAP_CLIENT,
        "sap-language": "FR"
    }

    response = requests.get(
        f"{BASE_URL}/Z_QM_SAMPLE_RESULTS",
        auth=HTTPBasicAuth(SAP_USER, SAP_PASS),
        headers=headers,
        cookies=cookies,
        params=params
    )

    print(f"Status : {response.status_code}")

    if response.status_code == 200:
        data = response.json()
        results = data.get("d", {}).get("results", [])
        print(f"{len(results)} enregistrement(s) reçu(s)\n")

        if results:
            # Affiche toutes les colonnes disponibles
            all_keys = list(results[0].keys())
            print(f">>> {len(all_keys)} colonnes détectées :")
            for i, key in enumerate(all_keys, 1):
                print(f"  {i:02d}. {key}")

            print("\n>>> Détail de chaque ligne :")
            for idx, row in enumerate(results, 1):
                print(f"\n--- Ligne {idx} ---")
                for key, val in row.items():
                    if key != "__metadata":
                        print(f"  {key:<35} = {val}")
        else:
            print("Aucun résultat retourné.")
    else:
        print(f"Erreur : {response.text[:500]}")

inspect_metadata()
get_all_columns(top=3)
>>> Erreur : {response.text[:300]}")

get_sample_results()>> Erreur : {response.text[:300]}")

get_sample_results()> Erreur : {response.text[:300]}")

get_sample_results()