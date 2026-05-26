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

def fetch_page(skip=0, top=1000):
    token, cookies = get_csrf_token()
    params = {
        "$top": top,
        "$skip": skip,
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
    if r.status_code != 200:
        print(f"Erreur {r.status_code}: {r.text[:300]}")
        return []
    return r.json().get("d", {}).get("results", [])

# Récupère en paginant jusqu'à 10 000 lignes max
all_rows = []
skip = 0
page_size = 1000
print("Pagination en cours...")
while True:
    page = fetch_page(skip=skip, top=page_size)
    if not page:
        break
    all_rows.extend(page)
    print(f"  skip={skip} -> {len(page)} lignes | total accumule : {len(all_rows)}")
    if len(page) < page_size:
        break
    skip += page_size
    if skip >= 10000:
        print("  (limite 10 000 atteinte)")
        break

print(f"\n>>> TOTAL : {len(all_rows)} lignes\n")

# Valeurs distinctes de CharacteristicText
char_texts = sorted(set(r["CharacteristicText"] for r in all_rows if r["CharacteristicText"]))
print(f"=== CharacteristicText distincts ({len(char_texts)}) ===")
for t in char_texts:
    print(f"  - {t}")

# Valeurs distinctes de MaterialDescription
mat_descs = sorted(set(r["MaterialDescription"] for r in all_rows if r["MaterialDescription"]))
print(f"\n=== MaterialDescription distincts ({len(mat_descs)}) ===")
for m in mat_descs:
    print(f"  - {m}")

# Valeurs distinctes de MaterialNumber
mat_nums = sorted(set(r["MaterialNumber"] for r in all_rows if r["MaterialNumber"]))
print(f"\n=== MaterialNumber distincts ({len(mat_nums)}) ===")
for n in mat_nums:
    print(f"  - {n}")

# Plage de dates (InspectionLotDate)
import datetime
dates = []
for r in all_rows:
    raw = r.get("InspectionLotDate", "")
    if raw and "/Date(" in raw:
        ts = int(raw.replace("/Date(", "").replace(")/", "")) / 1000
        dates.append(datetime.datetime.utcfromtimestamp(ts).date())
if dates:
    print(f"\n=== Plage de dates : {min(dates)} → {max(dates)} ===")
