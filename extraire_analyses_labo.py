"""
extraire_analyses_labo.py
Extrait les analyses du laboratoire depuis SAP via OData pour une date donnée
et produit un JSON compatible avec l'API Django bulk-by-date.

Usage :
    python extraire_analyses_labo.py 2021-03-31
    python extraire_analyses_labo.py 2021-03-31 --push
"""
import requests
from requests.auth import HTTPBasicAuth
import json
import re
import sys
from datetime import datetime, timedelta, date as date_cls

BASE_URL   = "http://srv-sap-prod.sar.sn:50000/sap/opu/odata/sap/Z_QM_SAMPLE_RESULTS_CDS"
# Service OData séparé qui expose `MaterialSampleText` (le champ porteur des codes Q1/Q2/Q3).
SAMPLE_URL = "http://srv-sap-prod.sar.sn:50000/sap/opu/odata/sap/QM_SAMPLE_OBJPAG_SRV"
SAP_USER   = "OPS"
SAP_PASS   = "Sar@S@lleC$2025"
SAP_CLIENT = "100"
ENTITY     = "Z_QM_SAMPLE_RESULTS"
AUTH       = HTTPBasicAuth(SAP_USER, SAP_PASS)

# Tags de quart dans MaterialSampleText :
#   FQ1/FQ2/FQ3 = analyse principale du quart (la "vraie" mesure)
#   Q1/Q2/Q3    = contrôles secondaires (ADOUCI, CTRL, CONT…)
# On privilégie les F-tags ; on retombe sur Q seul si pas de F.
PAT_F_QUART = re.compile(r"\bFQ([1-3])\b", re.IGNORECASE)
PAT_BARE_QUART = re.compile(r"\bQ([1-3])\b", re.IGNORECASE)
QUART_TO_CRENEAU = {"1": "h7", "2": "h15", "3": "h23"}

API_BASE   = "http://10.113.255.74:8002"
FEUILLE_ID = "analyses-laboratoire"


def load_produits_from_api():
    """
    Charge dynamiquement la liste des produits depuis la page Paramétrage Django.
    Retourne une liste de dicts {app, matnr, plant, lot}.
    Fallback sur liste vide si l'API est inaccessible.
    """
    try:
        r = requests.get(
            f"{API_BASE}/api/tags-ip21/",
            params={"feuille_id": FEUILLE_ID},
            timeout=5,
        )
        r.raise_for_status()
        configs = r.json()
        produits = []
        for cfg in configs:
            if cfg.get("feuille_id") != FEUILLE_ID:
                continue
            if cfg.get("source") != "sap":
                continue
            matnr = (cfg.get("sap_matnr") or "").strip()
            if not matnr:
                continue  # MATNR non configuré → skip
            produits.append({
                "app":   cfg["field_key"],
                "matnr": matnr,
                "plant": (cfg.get("sap_plant") or "").strip(),
                "lot":   (cfg.get("sap_lot") or "").strip() or None,
            })
        return produits
    except Exception as e:
        print(f"  Avertissement : impossible de charger la config SAP depuis l'API ({e})")
        return []

SLUGS_ORDRE = [
    "densite_15", "tv", "viscosite", "flash", "pi",
    "pct_5", "pct_10", "pct_20", "pct_50", "pct_90", "pct_95",
    "pf", "pct_dist", "residu", "congel", "p_trouble", "couleur", "cetane",
]

SLUG_TO_LABEL = {
    "densite_15": "Densité à 15°", "tv": "TV",       "viscosite": "Viscosité",
    "flash":      "Flash",         "pi": "PI",        "pct_5":     "5%",
    "pct_10":     "10%",           "pct_20": "20%",   "pct_50":    "50%",
    "pct_90":     "90%",           "pct_95": "95%",   "pf":        "PF",
    "pct_dist":   "%dist",         "residu": "Résidu","congel":    "Congel",
    "p_trouble":  "P° trouble",    "couleur":"Couleur","cetane":   "Cétane",
}


# ── Connexion ─────────────────────────────────────────────────────────────────

def get_csrf():
    r = requests.get(
        f"{BASE_URL}/$metadata", auth=AUTH,
        headers={"X-CSRF-Token": "Fetch", "Accept": "application/xml"},
        params={"sap-client": SAP_CLIENT},
    )
    r.raise_for_status()
    return r.headers.get("X-CSRF-Token"), r.cookies


# ── Requête OData paginée ─────────────────────────────────────────────────────

def odata_fetch(token, cookies, matnr, date, plant=None, lot=None, end_date=None):
    """Fetch Z_QM_SAMPLE_RESULTS sur une date ou une fenêtre [date, end_date]."""
    if end_date and end_date != date:
        f = (
            f"MaterialNumber eq '{matnr}' "
            f"and ResultCreationDate ge datetime'{date}T00:00:00' "
            f"and ResultCreationDate le datetime'{end_date}T23:59:59'"
        )
    else:
        f = f"MaterialNumber eq '{matnr}' and ResultCreationDate eq datetime'{date}T00:00:00'"
    if plant:
        f += f" and Plant eq '{plant}'"
    if lot:
        f += f" and InspectionLot eq '{lot}'"

    rows, skip = [], 0
    while True:
        r = requests.get(
            f"{BASE_URL}/{ENTITY}", auth=AUTH,
            headers={"Accept": "application/json", "X-CSRF-Token": token},
            cookies=cookies,
            params={
                "$filter": f, "$format": "json",
                "sap-client": SAP_CLIENT, "sap-language": "FR",
                "$top": 500, "$skip": skip,
            },
            timeout=20,
        )
        if r.status_code != 200:
            print(f"    ERREUR OData {r.status_code}: {r.text[:200]}")
            return None
        batch = r.json().get("d", {}).get("results", [])
        rows.extend(batch)
        if len(batch) < 500:
            break
        skip += 500
    return rows


# ── Mapping CharacteristicText → slug mesure ──────────────────────────────────

def get_slug(text):
    k = text.lower()
    if re.search(r"masse.*volum.*15|densit.*15", k):                        return "densite_15"
    if re.search(r"pression.*vapeur|vapeur.*reid|tension.*vapeur", k):      return "tv"
    if "visco" in k:                                                         return "viscosite"
    if re.search(r"clair|flash", k) and not re.search(r"jftot|top|middle|bottom", k): return "flash"
    if re.search(r"point.*initial|initial.*boiling|distillat.*initial", k): return "pi"
    if re.search(r"distillat.*05|analyse.*05|[\s(]05\s*%", k) and not re.search(r"50|95", k): return "pct_5"
    if re.search(r"distillat.*10|analyse.*10|[\s(]10\s*%", k) and not re.search(r"100|110", k): return "pct_10"
    if re.search(r"distillat.*20|analyse.*20|[\s(]20\s*%", k):              return "pct_20"
    if re.search(r"distillat.*50|analyse.*50|[\s(]50\s*%", k) and not re.search(r"visco|masse", k): return "pct_50"
    if re.search(r"distillat.*90|analyse.*90|[\s(]90\s*%", k):              return "pct_90"
    if re.search(r"distillat.*95|analyse.*95|[\s(]95\s*%", k):              return "pct_95"
    if re.search(r"point.*final|end.*point", k):                             return "pf"
    if re.search(r"r.sidu", k) and not re.search(r"conradson|asphal", k) and re.search(r"distillat|analyse", k): return "residu"
    if re.search(r"recouvr|perte|loss", k):                                  return "pct_dist"
    if re.search(r"congel|freezing|cristal|disparition|ecoulement", k):     return "congel"
    if "trouble" in k:                                                       return "p_trouble"
    if re.search(r"couleur|saybolt|color", k):                               return "couleur"
    if re.search(r"c.tane", k):                                              return "cetane"
    return None


# ── Vote majoritaire SampleNumber → créneau h7/h15/h23 ───────────────────────

def vote_creneau(rows):
    par_char = {}
    for r in rows:
        ch = r["CharacteristicNum"]
        pb = r["SampleNumber"].lstrip("0") or "0"
        par_char.setdefault(ch, set()).add(pb)

    votes = {}
    for pbs in par_char.values():
        if len(pbs) == 3:
            key = "|".join(sorted(pbs, key=lambda x: int(x) if x.isdigit() else 0))
            votes[key] = votes.get(key, 0) + 1

    mapping = {}
    if votes:
        top     = max(votes, key=votes.get)
        p0, p1, p2 = top.split("|")
        mapping = {p0: "h7", p1: "h15", p2: "h23"}
        tous    = sorted({r["SampleNumber"].lstrip("0") or "0" for r in rows},
                         key=lambda x: int(x) if x.isdigit() else 0)
        triplet = [p0, p1, p2]
        for pb in tous:
            if pb not in mapping:
                prev = [p for p in triplet if int(p) < int(pb)]
                mapping[pb] = mapping[prev[-1]] if prev else "h7"
    else:
        tous = sorted({r["SampleNumber"].lstrip("0") or "0" for r in rows},
                      key=lambda x: int(x) if x.isdigit() else 0)
        for i, pb in enumerate(tous):
            mapping[pb] = ["h7", "h15", "h23"][min(i, 2)]
    return mapping


# ── Mapping créneau via MaterialSampleText + timestamps ──────────────────────
#
# Modèle compris après audit :
#   - Z_QM_SAMPLE_RESULTS expose SampleNumber (000072…) = numéro local au lot.
#   - I_MaterialSample expose MaterialSample (200113354…) = identifiant global,
#     plus MaterialSampleText (KERO FQ3…), MaterialSampleChangedOn + ChangeTime
#     (timestamp précis de saisie en SAP).
#   - Pas de jointure directe par OData, mais les SampleNumber Z_QM (triés asc)
#     correspondent 1:1 aux MaterialSamples du même lot triés par
#     ChangedOn+ChangeTime asc.
#
# Règle de calcul de la "vraie" date de quart à partir du timestamp de saisie :
#   - FQ1, FQ2 : saisis le jour J du quart (après-midi/soir) → shift_date = J
#   - FQ3      : saisis le matin du lendemain (entre 0h et 12h) → shift_date = J-1
#                (sinon shift_date = J)
#
# On préfère systématiquement les F-tags (mesure principale) ; les bare Q
# (sans F) sont des contrôles qualité et utilisés en fallback uniquement.


def parse_change_time(time_str):
    """Parse 'PT07H13M11S' → (h, m, s)."""
    if not time_str:
        return (0, 0, 0)
    m = re.match(r"PT(\d+)H(\d+)M([\d.]+)S", time_str)
    if not m:
        return (0, 0, 0)
    return (int(m.group(1)), int(m.group(2)), int(float(m.group(3))))


def parse_sap_date(s):
    """Convertit '/Date(1778544000000)/' en datetime (UTC)."""
    if not s or "/Date(" not in str(s):
        return None
    ts = int(str(s).replace("/Date(", "").replace(")/", "")) / 1000
    return datetime.utcfromtimestamp(ts)


def shift_info_from_sample(text, changed_dt):
    """Calcule (shift_date, creneau, est_F_tag) à partir du texte et du timestamp.

    Retourne (None, None, None) si pas de marqueur Q reconnu.
    """
    if not text or not changed_dt:
        return (None, None, None)

    m = PAT_F_QUART.search(text)
    is_f = m is not None
    if not m:
        m = PAT_BARE_QUART.search(text)
    if not m:
        return (None, None, None)

    q = m.group(1)  # '1', '2', ou '3'
    creneau = QUART_TO_CRENEAU[q]

    # Q3 saisi avant 12h → c'est le quart soir de la veille
    if q == "3" and changed_dt.hour < 12:
        return (changed_dt.date() - timedelta(days=1), creneau, is_f)
    return (changed_dt.date(), creneau, is_f)


def fetch_samples_for_lots(inspection_lots, start_date, end_date):
    """Récupère I_MaterialSample pour les lots sur la fenêtre [start_date, end_date].

    Retourne une liste de dicts triés par (lot, changed_dt asc) :
      {lot, ms, text, changed_dt}
    """
    if not inspection_lots:
        return []
    out = []
    lots = sorted({lot for lot in inspection_lots if lot})
    batch = 10  # batch plus petit car le filtre par date allonge la requête
    date_filter = (
        f"MaterialSampleChangedOn ge datetime'{start_date}T00:00:00' "
        f"and MaterialSampleChangedOn le datetime'{end_date}T23:59:59'"
    )
    for i in range(0, len(lots), batch):
        chunk = lots[i:i + batch]
        lot_filter = " or ".join(f"InspectionLot eq '{lot}'" for lot in chunk)
        f = f"({lot_filter}) and ({date_filter})"
        try:
            r = requests.get(
                f"{SAMPLE_URL}/I_MaterialSample",
                auth=AUTH,
                headers={"Accept": "application/json"},
                params={
                    "$filter": f,
                    "$orderby": "MaterialSampleChangedOn asc, MaterialSampleChangeTime asc",
                    "$format": "json",
                    "sap-client": SAP_CLIENT,
                    "$top": 1000,
                },
                timeout=30,
            )
            if r.status_code != 200:
                continue
            for s in r.json().get("d", {}).get("results", []):
                lot = s.get("InspectionLot") or ""
                ms = s.get("MaterialSample") or ""
                text = (s.get("MaterialSampleText") or "").strip()
                base = parse_sap_date(s.get("MaterialSampleChangedOn"))
                if base is None or not lot or not ms:
                    continue
                h, mm, ss = parse_change_time(s.get("MaterialSampleChangeTime"))
                changed_dt = base.replace(hour=h, minute=mm, second=ss)
                out.append({
                    "lot": lot, "ms": ms, "text": text, "changed_dt": changed_dt,
                })
        except Exception:
            continue
    out.sort(key=lambda x: (x["lot"], x["changed_dt"]))
    return out


def build_sample_creneau_map(rows, samples, target_date):
    """Construit la map { (lot, sample_number) → creneau } pour `target_date`.

    Stratégie :
      1. Pour chaque lot, on a les SampleNumbers Z_QM (uniques, triés asc) et
         les MaterialSamples I_MaterialSample (triés chrono asc).
      2. Position-match : le N-ème SN ↔ le N-ème MS (dans la fenêtre commune).
      3. Pour chaque MS, on calcule shift_date+creneau via le tag Q + timestamp.
      4. On ne retient que les paires dont shift_date == target_date.
      5. On préfère les F-tags ; un MS sans tag Q est sauté.
    """
    out = {}
    rows_by_lot = {}
    for r in rows:
        rows_by_lot.setdefault(r.get("InspectionLot"), []).append(r)
    samples_by_lot = {}
    for s in samples:
        samples_by_lot.setdefault(s["lot"], []).append(s)

    for lot, lot_rows in rows_by_lot.items():
        unique_sns = sorted({r.get("SampleNumber") for r in lot_rows if r.get("SampleNumber")})
        ms_list = samples_by_lot.get(lot, [])
        if not unique_sns or not ms_list:
            continue
        # Décalage : si on a plus de MS que de SN, on aligne sur la queue
        # (les SN d'aujourd'hui correspondent aux MS modifiés sur la même fenêtre).
        # Si l'inverse (plus de SN que MS), on aligne sur la tête.
        if len(ms_list) >= len(unique_sns):
            offset = len(ms_list) - len(unique_sns)
            pairs = list(zip(unique_sns, ms_list[offset:]))
        else:
            pairs = list(zip(unique_sns, ms_list))

        # Première passe : ne garder que les F-tags pour la date cible
        for sn, ms_entry in pairs:
            shift_d, creneau, is_f = shift_info_from_sample(ms_entry["text"], ms_entry["changed_dt"])
            if shift_d != target_date or not creneau:
                continue
            if not is_f:
                continue  # on traite les contrôles Q-bare en seconde passe
            out[(lot, sn)] = (creneau, ms_entry["text"])

        # Seconde passe : compléter avec les bare Q-tags si pas de F pour ce créneau
        creneaux_pris = {c for (c, _t) in out.values() if (lot,) == (lot,)}
        # Reconstruire pour ce lot la liste des creneaux déjà attribués
        creneaux_pris_lot = {c for (l, _sn), (c, _t) in out.items() if l == lot}
        for sn, ms_entry in pairs:
            shift_d, creneau, is_f = shift_info_from_sample(ms_entry["text"], ms_entry["changed_dt"])
            if shift_d != target_date or not creneau or is_f:
                continue
            if creneau in creneaux_pris_lot:
                continue
            if (lot, sn) not in out:
                out[(lot, sn)] = (creneau, ms_entry["text"])
                creneaux_pris_lot.add(creneau)
    return out


# ── Formater valeur numérique SAP ─────────────────────────────────────────────

def fmt(val):
    if val is None or str(val).strip() in ("", "None"):
        return ""
    try:
        return f"{float(val):.10g}"
    except Exception:
        return str(val).strip()


# ── Extraction d'un produit ───────────────────────────────────────────────────

def extraire_produit(token, cookies, produit, date):
    """Extrait les valeurs (slug, creneau) → valeur pour un produit et une date.

    La date est celle du QUART (shift_date), pas celle de la saisie SAP.
    On élargit la fenêtre de fetch à [date, date+1] pour capter les Q3 saisis
    le lendemain matin.
    """
    app   = produit["app"]
    plant = produit.get("plant") or None
    lot   = produit.get("lot") or None

    target_date = datetime.strptime(date, "%Y-%m-%d").date()
    end_date    = (target_date + timedelta(days=1)).isoformat()

    # 1) Z_QM_SAMPLE_RESULTS sur la fenêtre [D, D+1]
    rows = odata_fetch(token, cookies, produit["matnr"], date, plant=plant, lot=lot, end_date=end_date)
    if rows is None:
        print(f"    Erreur de connexion")
        return {}
    if not rows:
        print(f"    0 résultat sur la fenêtre")
        return {}

    nb_samples = len({(r["InspectionLot"], r["SampleNumber"]) for r in rows})
    print(f"    {len(rows)} ligne(s) / {nb_samples} sample(s) Z_QM sur [{date}…{end_date}]")

    # 2) I_MaterialSample sur la même fenêtre, pour les lots concernés
    lots = {r.get("InspectionLot") for r in rows if r.get("InspectionLot")}
    samples = fetch_samples_for_lots(lots, date, end_date)
    print(f"    {len(samples)} MaterialSample(s) sur fenêtre, {len(lots)} lot(s)")

    # 3) Mapping (lot, SampleNumber) → creneau via tag F/Q + shift_date
    cre_map = build_sample_creneau_map(rows, samples, target_date)
    if cre_map:
        details = {}
        for (lot, sn), (creneau, text) in cre_map.items():
            details.setdefault(creneau, []).append(text)
        msg = ", ".join(f"{c}={d}" for c, d in sorted(details.items()))
        print(f"    Quart attribué : {msg}")
    else:
        print(f"    AUCUN sample F/Q valable pour le quart du {date}")
        return {}

    # 4) Pour chaque ligne, attribuer la valeur au bon créneau
    valeurs = {}  # (slug, creneau) → dernière valeur
    for r in rows:
        key = (r.get("InspectionLot"), r.get("SampleNumber"))
        mapping = cre_map.get(key)
        if not mapping:
            continue
        creneau, _text = mapping
        slug = get_slug(r.get("CharacteristicText", ""))
        if not slug:
            continue
        val = fmt(r.get("MeasuredValue"))
        if val:
            valeurs[(slug, creneau)] = val
    return valeurs


# ── Détection de changement ───────────────────────────────────────────────────

def hash_payload(payload):
    """Hash du contenu du payload pour détecter les changements."""
    import hashlib
    contenu = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    return hashlib.md5(contenu.encode()).hexdigest()

def lire_hash_precedent(date_sap):
    path = f"c:/deploy/OpsDigital/analyses_labo_{date_sap}.hash"
    try:
        with open(path, "r") as f:
            return f.read().strip()
    except FileNotFoundError:
        return None

def sauver_hash(date_sap, h):
    path = f"c:/deploy/OpsDigital/analyses_labo_{date_sap}.hash"
    with open(path, "w") as f:
        f.write(h)


# ── MAIN ──────────────────────────────────────────────────────────────────────

def process_date(token, cookies, produits, date_api, push):
    """Extrait + (option) push pour UNE date donnée."""
    date_sap  = date_api.replace("-", "")
    json_file = f"c:/deploy/OpsDigital/analyses_labo_{date_sap}.json"

    print(f"\n{'-'*55}")
    print(f"  Traitement quart du {date_api}")
    print(f"{'-'*55}\n")

    # Initialiser 18 lignes x N produits
    rows_out = {}
    for slug in SLUGS_ORDRE:
        row = {"property": SLUG_TO_LABEL[slug]}
        for p in produits:
            row[p["app"]] = {"h7": "", "h15": "", "h23": ""}
        rows_out[slug] = row

    # Boucle produits
    for produit in produits:
        app = produit["app"]
        info = f"MATNR={produit['matnr']}"
        if produit.get("plant"):
            info += f" Plant={produit['plant']}"
        if produit.get("lot"):
            info += f" Lot={produit['lot']}"
        print(f"  >> {app} ({info})...")

        valeurs = extraire_produit(token, cookies, produit, date_api)

        nb = 0
        for (slug, creneau), val in valeurs.items():
            if slug in rows_out:
                rows_out[slug][app][creneau] = val
                nb += 1
        if valeurs:
            print(f"    {nb} valeur(s) injectée(s)")

    # Construction payload
    rows_list = [rows_out[slug] for slug in SLUGS_ORDRE]
    payload   = {"date": date_api, "rows": rows_list}

    # Récapitulatif
    print(f"\n  Récap pour {date_api} :")
    nb_total = 0
    for slug in SLUGS_ORDRE:
        row = rows_out[slug]
        nb  = sum(1 for p in produits
                  if any(row[p["app"]][h] for h in ("h7", "h15", "h23")))
        if nb:
            nb_total += nb
            print(f"    {SLUG_TO_LABEL[slug]:<17} : {nb} produit(s) avec données")
    if not nb_total:
        print(f"    (aucune donnée — payload vide)")

    # Détection de changement
    nouveau_hash   = hash_payload(payload)
    precedent_hash = lire_hash_precedent(date_sap)

    if nouveau_hash == precedent_hash:
        print(f"\n  Aucune modification SAP depuis le dernier push — skip {date_api}.")
        return

    print(f"\n  Nouvelles données SAP détectées pour {date_api}.")

    # Push vers API Django
    if push:
        print(f"  Envoi vers API Django...")
        url = f"{API_BASE.rstrip('/')}/api/analyses-laboratoire/bulk-by-date/"
        try:
            r = requests.post(
                url,
                data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                headers={"Content-Type": "application/json; charset=utf-8"},
                timeout=30,
            )
            if r.status_code in (200, 201):
                print(f"  API : succès ! ({r.status_code})")
                sauver_hash(date_sap, nouveau_hash)
            else:
                print(f"  API erreur {r.status_code} : {r.text[:300]}")
        except Exception as e:
            print(f"  API exception : {e}")

    # Sauvegarde JSON locale
    try:
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        print(f"  JSON sauvegardé : {json_file}")
    except PermissionError:
        print(f"  JSON non sauvegardé (fichier verrouillé).")


def main():
    # ── Arguments ────────────────────────────────────────────────────────────
    # Sans argument : traite [hier, aujourd'hui] (mode planificateur).
    # Avec une date YYYY-MM-DD : traite cette date uniquement.
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    push = "--push" in sys.argv

    if args:
        date_str = args[0]
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            print(f"Date invalide '{date_str}'. Format attendu : YYYY-MM-DD")
            sys.exit(1)
        dates_a_traiter = [date_str]
    else:
        today = datetime.today().date()
        yesterday = today - timedelta(days=1)
        # IMPORTANT : on traite hier AVANT aujourd'hui, parce que les FQ3
        # d'hier sont saisis ce matin et doivent etre attribues a hier.
        dates_a_traiter = [yesterday.isoformat(), today.isoformat()]

    print(f"\n{'='*55}")
    print(f"  Extraction analyses labo OData — dates : {dates_a_traiter}")
    print(f"{'='*55}\n")

    # ── Chargement config produits depuis Paramétrage Django ─────────────────
    produits = load_produits_from_api()
    if not produits:
        print("  Aucun produit SAP configuré dans le Paramétrage. Arrêt.")
        sys.exit(1)
    print(f"  Config Paramétrage : {len(produits)} produit(s) SAP chargé(s)")

    # ── Connexion SAP ─────────────────────────────────────────────────────────
    try:
        token, cookies = get_csrf()
        print(f"  Connexion SAP OData : OK")
    except Exception as e:
        print(f"  Connexion SAP OData ERREUR : {e}")
        sys.exit(1)

    # ── Traitement de chaque date ────────────────────────────────────────────
    for date_api in dates_a_traiter:
        process_date(token, cookies, produits, date_api, push)

    print(f"\n{'='*55}\n")


if __name__ == "__main__":
    main()
