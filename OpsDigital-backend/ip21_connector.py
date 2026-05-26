"""
Connecteur IP21 (AspenTech InfoPlus.21) via pyodbc / AspenTech SQLplus.

Usage :
    from ip21_connector import get_current_value

    data = get_current_value("30LI008")
    # → {"tag": "30LI008", "value": 9.5437, "timestamp": "...", "description": "EAU DOUCE T341", "unit": "M"}
    # → None si la connexion ou la requête échoue

Configuration IP21 → champs Django Production :
    TAG_TO_PRODUCTION_FIELD = {
        "30LI008": "eau_traitee_niveau_t341",
        # Ajouter d'autres tags ici au fur et à mesure
    }
"""

import logging
import pyodbc

logger = logging.getLogger(__name__)

IP21_SERVER = "SAR-IP21-V12"
_CONN_STRING = f"DRIVER={{AspenTech SQLplus}};HOST={IP21_SERVER}"

# Mapping tag IP21 → liste de champs (slugs) dans AtmMeroxPoint
# Un tag peut alimenter plusieurs champs à la fois.
TAG_TO_ATM_MEROX_FIELD: dict[str, list[str]] = {
    "17FC001.MEAS": ["charge_brut_17_ft_001_debit_charge"],
    "17TC025.MEAS": ["four_f171_17_tc_025_transfert_f_171"],
    "17TI631.MEAS": ["four_f171_17_tt_631_t_fumee_f_171"],
    "10PC022": ["i_train_brut_10_pc_022_pression_d120"],
    "10TI062": ["i_train_brut_10_ti_062_t_entree_d120"],
    "10LDC029": ["d120_10_kdi_029_niv_eau_d120"],
    "10TI055": ["four_f141_10_ti_055_t_fumee_hautrad_f_141"],
    "10TI040": ["four_f141_10_ti_040_t_transf_f_141"],
    "10TI086": ["four_f_101_10_ti_086_t_entree_brut_f_101"],
    "10TI001": ["four_f_101_10_ti_001_t_transf_f101"],
    "10TI022": ["four_f_101_10_fi_002_fumee_rad_f101"],
    "10FI027A": ["four_f_101_10_fi_027_a_passe_a"],
    "10FI027B": ["four_f_101_10_fi_027_b_passe_b"],
    "10FI027C": ["four_f_101_10_fi_027_c_passe_c"],
    "10FI027D": ["four_f_101_10_fi_027_d_passe_d"],
    "10PI001": ["c101_10_pi_001_press_tete_c101"],
    "10TC002": ["c101_10_fi_002_temp_tete_c101"],
    "10PI002": ["c105_10_pi_002_press_c105"],
    "10PI053": ["c_106_10_pi_053_press_c106"],
    "10PI008": ["c141_10_pi_008_vide_z_flash"],
    "10FC036": ["empty_category_debit_h20_g122"],
    "17PC022.MEAS": ["c171_17_pc_022_press_tete_c171"],
    "17TC017.MEAS": ["c171_17_tc_017_temp_tete_c171"],
    "80PI006": ["merox_80_pi_006_press_sortie_merox"],
    "80FI002": ["merox_80_fi_002_debit_chrge_merox"],
}

# Mapping tag IP21 → liste de champs (slugs) dans ProductionPoint
# Un tag peut alimenter plusieurs champs à la fois.
TAG_TO_PRODUCTION_FIELD: dict[str, list[str]] = {
    "30LI002": ["fo_d349_30lj002"],
    "37LI018.PNT": ["d362_37_li_018_niveau_d362"],
    "30LI008": ["eau_traitee_niveau_t341"],
    "30PI027": ["valeur_30pi027_press_reseau_10b"],
    "30PI050": ["valeur_30pi050_press_reseau_6b"],
    "10TI913": ["valeur_10ti193_t_vap_sortie_surch_f101"],
    "20FI004": ["autres_producteurs_20fi1052_debit_vap_d242"],
    "30TC002": ["fo_d349_30tc002"],
    "30AI004": ["h302_30qi004_o2_fumees_chen"],
    "30FI005": ["h302_30fi005_debit_vap_h_302"],
    "30PI040": ["air_eau_ref_press_air_instrum_30_pi_040"],
    "30PI068": ["air_eau_ref_lancement_30pi_068"],
    "30FI036": ["air_eau_ref_debit_eau_refroidissement_30_fi_036"],
    "30TI014": ["air_eau_ref_t_eau_circulation_retour_30_ti_014"],
    "30FI012": ["h_341_30f1012"],
    "30AI002": ["h_341_30a1002_o2_fumees_chem"],
    "10FI037": ["autres_producteurs_10fi1052_debit_vap_e143"],
    "30FI001": ["eau_traitee_debit_permo_a", "eau_traitee_debit_permo_b"],
}


def _get_connection() -> pyodbc.Connection:
    conn = pyodbc.connect(_CONN_STRING, timeout=5)
    conn.setdecoding(pyodbc.SQL_CHAR, encoding="latin-1")
    conn.setdecoding(pyodbc.SQL_WCHAR, encoding="latin-1")
    conn.setencoding(encoding="latin-1")
    return conn


def get_current_value(tag: str) -> dict | None:
    """
    Retourne la valeur courante d'un tag IP21.

    Retourne un dict :
        {"tag": str, "value": float|None, "timestamp": str, "description": str|None, "unit": str|None}
    Retourne None si la connexion échoue ou si le tag est introuvable.
    """
    try:
        conn = _get_connection()
        cursor = conn.cursor()
        cursor.execute(
            f'SELECT IP_INPUT_VALUE, IP_INPUT_TIME, IP_DESCRIPTION, IP_ENG_UNITS FROM "{tag}"'
        )
        row = cursor.fetchone()
        conn.close()

        if row is None:
            logger.warning("IP21 : tag '%s' introuvable (aucune ligne retournée).", tag)
            return None

        value = round(float(row[0]), 4) if row[0] is not None else None
        return {
            "tag": tag,
            "value": value,
            "timestamp": str(row[1]) if row[1] is not None else None,
            "description": str(row[2]) if row[2] is not None else None,
            "unit": str(row[3]) if row[3] is not None else None,
        }
    except Exception as exc:
        logger.warning("IP21 : échec lecture tag '%s' : %s", tag, exc)
        return None
