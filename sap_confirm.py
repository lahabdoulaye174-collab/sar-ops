import requests, re
from requests.auth import HTTPBasicAuth

BASE_URL   = "http://srv-sap-prod.sar.sn:50000/sap/opu/odata/sap/Z_QM_SAMPLE_RESULTS_CDS"
SAP_USER   = "OPS"
SAP_PASS   = "Sar@S@lleC$2025"
SAP_CLIENT = "100"
ENTITY     = "Z_QM_SAMPLE_RESULTS"

def get_csrf():
    r = requests.get(f"{BASE_URL}/$metadata", auth=HTTPBasicAuth(SAP_USER, SAP_PASS),
                     headers={"X-CSRF-Token": "Fetch", "Accept": "application/xml"},
                     params={"sap-client": SAP_CLIENT})
    return r.headers.get("X-CSRF-Token"), r.cookies

TOKEN, COOKIES = get_csrf()

def query(filter_str, top=200):
    r = requests.get(f"{BASE_URL}/{ENTITY}", auth=HTTPBasicAuth(SAP_USER, SAP_PASS),
                     headers={"Accept": "application/json", "X-CSRF-Token": TOKEN},
                     cookies=COOKIES,
                     params={"$filter": filter_str, "$format": "json",
                             "sap-client": SAP_CLIENT, "sap-language": "FR", "$top": top})
    if r.status_code != 200:
        return []
    return r.json().get("d", {}).get("results", [])

SLUG_PATTERNS = [
    ("densite_15", r"masse.*volum.*15|densit.*15"),
    ("tv",         r"pression.*vapeur|vapeur.*reid|tension.*vapeur"),
    ("viscosite",  r"visco"),
    ("flash",      r"clair|flash"),
    ("pi",         r"point.*initial|initial.*boiling|distillat.*initial"),
    ("pct_5",      r"distillat.*05|analyse.*05"),
    ("pct_10",     r"distillat.*10|analyse.*10"),
    ("pct_20",     r"distillat.*20|analyse.*20"),
    ("pct_50",     r"distillat.*50|analyse.*50"),
    ("pct_90",     r"distillat.*90|analyse.*90"),
    ("pct_95",     r"distillat.*95|analyse.*95"),
    ("pf",         r"point.*final|end.*point"),
    ("pct_dist",   r"recouvr|perte|loss"),
    ("residu",     r"r.sidu.*(distillat|analyse)|analyse.*r.sidu"),
    ("congel",     r"congel|freezing|cristal|disparition|ecoulement"),
    ("p_trouble",  r"trouble"),
    ("couleur",    r"couleur|saybolt|color"),
    ("cetane",     r"c.tane"),
]
ALL_SLUGS = [s for s, _ in SLUG_PATTERNS]

def match_slug(text):
    k = text.lower()
    for slug, pattern in SLUG_PATTERNS:
        if re.search(pattern, k):
            return slug
    return None

def get_chars(matnr, plant=None):
    f = f"MaterialNumber eq '{matnr}'"
    if plant:
        f += f" and Plant eq '{plant}'"
    rows = query(f, top=200)
    return sorted(set(row["CharacteristicText"] for row in rows if row["CharacteristicText"]))

# 14 produits complets avec MATNR confirmes
PRODUITS_14 = [
    ("essenceLeger",  "1200", "RAFF"),
    ("essenceTotale", "5003", "RAFF"),
    ("naphta",        "1203", "RAFF"),
    ("kerosene",      "1304", "RAFF"),
    ("goAtm",         "5014", "RAFF"),
    ("goSv",          "5015", "RAFF"),
    ("goTotal",       "5016", "RAFF"),
    ("goDeTete",      "1306", "RAFF"),
    ("goLourd",       "1305", "RAFF"),
    ("residuSv",      "5005", "RAFF"),
    ("residuAtm",     "1401", None),
    ("reformat",      "1205", "RAFF"),
    ("g201",          "1203", "RAFF"),
    ("g202",          "1203", "RAFF"),
]

print("=" * 65)
print("CONFIRMATION 14 PRODUITS + 18 MESURES SUR SAP PROD")
print("=" * 65)

for app, matnr, plant in PRODUITS_14:
    f = f"MaterialNumber eq '{matnr}'"
    if plant:
        f += f" and Plant eq '{plant}'"
    rows = query(f, top=1)
    if not rows:
        print(f"\n  {app:<20} MATNR={matnr} Plant={plant or '-'} -> ABSENT SUR SAP")
        continue

    mat_desc = rows[0]['MaterialDescription']
    chars = get_chars(matnr, plant)
    slugs_found = set()
    for c in chars:
        s = match_slug(c)
        if s:
            slugs_found.add(s)

    manquants = [s for s in ALL_SLUGS if s not in slugs_found]
    statut = "OK" if rows else "ABSENT"

    print(f"\n  {app:<20} MATNR={matnr} Plant={plant or '-':<4} [{mat_desc}]")
    print(f"    Produit SAP : {statut}")
    print(f"    Mesures     : {len(slugs_found)}/18 -> {', '.join(sorted(slugs_found)) or 'aucune'}")
    if manquants:
        print(f"    Absentes    : {', '.join(manquants)}")
