"""
Audit etape 1 : metadata complet des services QM pour comprendre le modele.
Pour chaque service : EntitySets, EntityTypes, Associations/Navigations.
"""
import re
import requests
from requests.auth import HTTPBasicAuth

AUTH = HTTPBasicAuth("OPS", "Sar@S@lleC$2025")
BASE = "http://srv-sap-prod.sar.sn:50000/sap/opu/odata/sap"
SERVICES = [
    "Z_QM_SAMPLE_RESULTS_CDS",
    "QM_SAMPLE_OBJPAG_SRV",
    "QM_RESULT_HISTORY_SRV",
    "QM_INSPLOT_OBJECTPAGE_SRV",
    "QM_INSPLOTMNG_SRV",
]


def get_metadata(srv):
    r = requests.get(
        f"{BASE}/{srv}/$metadata",
        auth=AUTH,
        params={"sap-client": "100"},
        timeout=30,
    )
    if r.status_code != 200:
        return None
    return r.text


def list_sets_and_types(srv, txt):
    print(f"\n{'='*70}")
    print(f"SERVICE : {srv}")
    print(f"{'='*70}")

    # EntitySets et leur type
    sets = re.findall(r'<EntitySet Name="([^"]+)" EntityType="[^"]*?\.([^"]+)"', txt)
    print(f"\n>>> {len(sets)} EntitySets :")
    for n, t in sets:
        print(f"    {n:<55} -> {t}")

    # Pour chaque EntityType, lister ses Property
    print(f"\n>>> EntityTypes (champs cle uniquement) :")
    for m in re.finditer(r'<EntityType Name="([^"]+)"[^>]*>([\s\S]*?)</EntityType>', txt):
        name = m.group(1)
        body = m.group(2)
        keys = re.findall(r'<PropertyRef Name="([^"]+)"', body)
        props = re.findall(r'<Property Name="([^"]+)" Type="([^"]+)"', body)
        if any(k.lower() in name.lower() for k in ("sample", "inspection", "lot", "result", "characteristic", "draw")):
            print(f"\n    [{name}]  Cles: {keys}")
            for n, t in props:
                tag = "  KEY" if n in keys else ""
                # met en relief les champs date
                if "Date" in t or "Time" in t:
                    tag += "  <DATETIME>"
                if any(k in n.lower() for k in ("number", "sample", "lot", "drawing", "text", "date", "time")):
                    print(f"      {n:<40} : {t}{tag}")


def main():
    for srv in SERVICES:
        txt = get_metadata(srv)
        if not txt:
            print(f"\n!! {srv} : metadata indisponible")
            continue
        list_sets_and_types(srv, txt)


if __name__ == "__main__":
    main()
