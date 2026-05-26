import requests
from requests.auth import HTTPBasicAuth

BASE_URL = "http://srv-sap-prod.sar.sn:50000/sap/opu/odata/sap/Z_QM_SAMPLE_RESULTS_CDS"
SAP_USER = "OPS"
SAP_PASS = "Sar@S@lleC$2025"
SAP_CLIENT = "100"

def get_csrf_token():
    headers = {"X-CSRF-Token": "Fetch", "Accept": "application/json"}
    r = requests.get(f"{BASE_URL}/$metadata", auth=HTTPBasicAuth(SAP_USER, SAP_PASS),
                     headers=headers, params={"sap-client": SAP_CLIENT})
    return r.headers.get("X-CSRF-Token"), r.cookies

def query(filter_str, label, top=5):
    token, cookies = get_csrf_token()
    params = {
        "$top": top,
        "$filter": filter_str,
        "$format": "json",
        "sap-client": SAP_CLIENT,
        "sap-language": "FR"
    }
    r = requests.get(
        f"{BASE_URL}/Z_QM_SAMPLE_RESULTS",
        auth=HTTPBasicAuth(SAP_USER, SAP_PASS),
        headers={"Accept": "application/json", "X-CSRF-Token": token},
        cookies=cookies,
        params=params
    )
    results = r.json().get("d", {}).get("results", []) if r.status_code == 200 else []
    print(f"\n=== {label} ({len(results)} lignes) ===")
    for row in results:
        print(f"  MaterialNumber={row['MaterialNumber']} | MaterialDescription={row['MaterialDescription']}"
              f" | CharacteristicText={row['CharacteristicText']} | MeasuredValue={row['MeasuredValue']}")
    if not results:
        print("  (aucun resultat)")

# 1. FUEL SOUS VIDE = residu_sv ?
query("MaterialDescription eq 'FUEL SOUS VIDE'", "FUEL SOUS VIDE -> residu_sv ?")

# 2. ESSENCE = essence_totale ?
query("MaterialDescription eq 'ESSENCE'", "ESSENCE -> essence_totale ?")

# 3. SUPERCARBURANT = essence_totale ?
query("MaterialDescription eq 'SUPERCARBURANT'", "SUPERCARBURANT -> essence_totale ?")

# 4. residu_atm : chercher des candidats avec "RESIDU" ou "ATM"
query("substringof('RESIDU',MaterialDescription) or substringof('ATM',MaterialDescription)",
      "Candidats residu_atm (RESIDU ou ATM dans MaterialDescription)")

# 5. g201 / g202 : chercher par MaterialNumber 201, 202 ou description G201/G202
query("MaterialNumber eq '201' or MaterialNumber eq '202' or "
      "substringof('G201',MaterialDescription) or substringof('G202',MaterialDescription) or "
      "substringof('201',MaterialDescription) or substringof('202',MaterialDescription)",
      "Candidats g201 / g202")

# 6. pct_dist : chercher 'Residu' dans CharacteristicText
query("substringof('Residu',CharacteristicText) or substringof('RESIDU',CharacteristicText)",
      "Candidats pct_dist (%dist) dans CharacteristicText")
