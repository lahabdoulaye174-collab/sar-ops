"""
Migration de données : initialise les configs IP21 à partir des mappings codés en dur
dans ip21_connector.py (TAG_TO_PRODUCTION_FIELD et TAG_TO_ATM_MEROX_FIELD).

Seuls les champs ayant un tag IP21 configuré sont créés avec source='ip21'.
Les autres champs restent en mode 'manual' par défaut (non enregistrés en base).
"""
from django.db import migrations


# ── Production : slug → clé frontend ────────────────────────────────────────
_PRODUCTION_SLUG_TO_FK = {
    'fo_d349_30lj002': 'FO D349_30LJ002',
    'fo_d349_30tc002': 'FO D349_30TC002',
    'd362_37_li_018_niveau_d362': 'D362_37 LI 018 NIVEAU  D362',
    'h_341_30f1012': 'H 341_30F1012',
    'h_341_30a1002_o2_fumees_chem': 'H 341_30A1002 O2 Fumées Chem',
    'autres_producteurs_20fi1052_debit_vap_d242': 'Autres producteurs_20FI1052 Débit Vap D242',
    'autres_producteurs_10fi1052_debit_vap_e143': 'Autres producteurs_10FI1052 Débit Vap E143',
    'valeur_30pi027_press_reseau_10b': 'valeur_30PI027 Press Reseau 10B',
    'valeur_30pi050_press_reseau_6b': 'valeur_30PI050 Press Reseau 6B',
    'valeur_10ti193_t_vap_sortie_surch_f101': 'valeur_10TI193 T°Vap Sortie Surch F101',
    'h302_30fi005_debit_vap_h_302': 'H302_30FI005 Débit vap H 302',
    'h302_30qi004_o2_fumees_chen': 'H302_30QI004 O2 Fumées Chen',
    'eau_traitee_debit_permo_a': 'eau traitée_Débit Permo A',
    'eau_traitee_debit_permo_b': 'eau traitée_Débit Permo B',
    'eau_traitee_niveau_t341': 'eau traitée_Niveau T341',
    'air_eau_ref_press_air_instrum_30_pi_040': 'AIR/EAU REF_Press AIR instrum 30 PI 040',
    'air_eau_ref_lancement_30pi_068': 'AIR/EAU REF_Lancement 30PI 068',
    'air_eau_ref_debit_eau_refroidissement_30_fi_036': 'AIR/EAU REF_Débit eau refroidissement 30 FI 036',
    'air_eau_ref_t_eau_circulation_retour_30_ti_014': 'AIR/EAU REF_T° eau circulation retour 30 TI 014',
}

# TAG IP21 → slugs production (depuis ip21_connector.py)
_TAG_TO_PRODUCTION_SLUG = {
    '30LI002': ['fo_d349_30lj002'],
    '37LI018.PNT': ['d362_37_li_018_niveau_d362'],
    '30LI008': ['eau_traitee_niveau_t341'],
    '30PI027': ['valeur_30pi027_press_reseau_10b'],
    '30PI050': ['valeur_30pi050_press_reseau_6b'],
    '10TI913': ['valeur_10ti193_t_vap_sortie_surch_f101'],
    '20FI004': ['autres_producteurs_20fi1052_debit_vap_d242'],
    '30TC002': ['fo_d349_30tc002'],
    '30AI004': ['h302_30qi004_o2_fumees_chen'],
    '30FI005': ['h302_30fi005_debit_vap_h_302'],
    '30PI040': ['air_eau_ref_press_air_instrum_30_pi_040'],
    '30PI068': ['air_eau_ref_lancement_30pi_068'],
    '30FI036': ['air_eau_ref_debit_eau_refroidissement_30_fi_036'],
    '30TI014': ['air_eau_ref_t_eau_circulation_retour_30_ti_014'],
    '30FI012': ['h_341_30f1012'],
    '30AI002': ['h_341_30a1002_o2_fumees_chem'],
    '10FI037': ['autres_producteurs_10fi1052_debit_vap_e143'],
    '30FI001': ['eau_traitee_debit_permo_a', 'eau_traitee_debit_permo_b'],
}

# ── ATM/Merox : slug → clé frontend ─────────────────────────────────────────
_ATM_MEROX_SLUG_TO_FK = {
    'charge_brut_pres_entree_unite': 'Charge brut_Pres° Entrée UNITE',
    'charge_brut_17_ft_001_debit_charge': 'Charge brut_17 FT 001 Débit charge',
    'i_train_brut_10_pc_022_pression_d120': "I° Train Brut_10 PC 022 Préssion D120",
    'i_train_brut_10_ti_062_t_entree_d120': "I° Train Brut_10 TI 062 T° Entrée D120",
    'd120_10_kdi_029_niv_eau_d120': 'D120_10 KDI 029 Niv Eau D120',
    'four_f171_17_tc_025_transfert_f_171': 'FOUR F171_17 TC 025 Transfert F 171',
    'four_f171_17_tt_631_t_fumee_f_171': 'FOUR F171_17 TT 631 T° FUMEE F 171',
    'four_f141_10_ti_055_t_fumee_hautrad_f_141': 'FOUR F141_10 TI 055 T° Fumée HAUTRAD F 141',
    'four_f141_10_ti_040_t_transf_f_141': 'FOUR F141_10 TI 040 T° Transf F 141',
    'four_f_101_10_ti_086_t_entree_brut_f_101': 'FOUR F 101_10 TI 086 T° Entrée Brut F 101',
    'four_f_101_10_ti_001_t_transf_f101': 'FOUR F 101_10 TI 001 T° Transf F101',
    'four_f_101_10_fi_002_fumee_rad_f101': 'FOUR F 101_10 FI 002 Fumée Rad F101',
    'four_f_101_10_fi_027_a_passe_a': 'FOUR F 101_10 FI 027 A passe A',
    'four_f_101_10_fi_027_b_passe_b': 'FOUR F 101_10 FI 027 B passe B',
    'four_f_101_10_fi_027_c_passe_c': 'FOUR F 101_10 FI 027 C passe C',
    'four_f_101_10_fi_027_d_passe_d': 'FOUR F 101_10 FI 027 D passe D',
    'c101_10_pi_001_press_tete_c101': 'C101_10 PI 001 press Tete C101',
    'c101_10_fi_002_temp_tete_c101': 'C101_10 FI 002 Temp Tete C101',
    'c101_amime_neut_c101': 'C101_Amime Neut --> C101',
    'c101_amime_film_c101': 'C101_Amime Film --> C101',
    'c101_ph_eau_d_102': 'C101_PH EAU D 102',
    'c105_10_pi_002_press_c105': 'C105_10 PI 002 Press C105',
    'c105_amime_film_c105': 'C105_Amime Film --> C105',
    'c_106_10_pi_053_press_c106': 'C 106_10 PI 053 Press C106',
    'c114_ph_eau_d_141': 'C114_PH EAU D 141',
    'c141_10_pi_008_vide_z_flash': 'C141_10 PI 008 Vide Z Flash',
    'c141_amime_neut_c141': 'C141_Amime Neut --> C141',
    'c141_amime_film_c141': 'C141_Amime Film --> C141',
    'c171_amime_film_c171': 'C171_Amime Film --> C171',
    'c171_amime_neut_c171': 'C171_Amime Neut --> C171',
    'c171_17_pc_022_press_tete_c171': 'C171_17 PC 022 Press Tete C171',
    'c171_17_tc_017_temp_tete_c171': 'C171_17 TC 017 Temp Tete C171',
    'c171_ph_eau_d_171': 'C171_PH EAU D 171',
    'merox_80_pi_006_press_sortie_merox': 'MEROX_80 PI 006 Press Sortie MEROX',
    'merox_pct_pompe_sode_3_b': 'MEROX_% Pompe Sode 3°B',
    'merox_80_fi_002_debit_chrge_merox': 'MEROX_80 FI 002 DEBIT CHRGE MEROX',
    'dope_injection_dope_go': 'DOPE_Injection Dope GO',
    'dope_injection_dope_fo': 'DOPE_Injection Dope FO',
    'empty_category_debit_h20_g122': '__empty___DEBIT H20 G122',
}

# TAG IP21 → slugs atm_merox (depuis ip21_connector.py)
_TAG_TO_ATM_MEROX_SLUG = {
    '17FC001.MEAS': ['charge_brut_17_ft_001_debit_charge'],
    '17TC025.MEAS': ['four_f171_17_tc_025_transfert_f_171'],
    '17TI631.MEAS': ['four_f171_17_tt_631_t_fumee_f_171'],
    '10PC022': ['i_train_brut_10_pc_022_pression_d120'],
    '10TI062': ['i_train_brut_10_ti_062_t_entree_d120'],
    '10LDC029': ['d120_10_kdi_029_niv_eau_d120'],
    '10TI055': ['four_f141_10_ti_055_t_fumee_hautrad_f_141'],
    '10TI040': ['four_f141_10_ti_040_t_transf_f_141'],
    '10TI086': ['four_f_101_10_ti_086_t_entree_brut_f_101'],
    '10TI001': ['four_f_101_10_ti_001_t_transf_f101'],
    '10TI022': ['four_f_101_10_fi_002_fumee_rad_f101'],
    '10FI027A': ['four_f_101_10_fi_027_a_passe_a'],
    '10FI027B': ['four_f_101_10_fi_027_b_passe_b'],
    '10FI027C': ['four_f_101_10_fi_027_c_passe_c'],
    '10FI027D': ['four_f_101_10_fi_027_d_passe_d'],
    '10PI001': ['c101_10_pi_001_press_tete_c101'],
    '10TC002': ['c101_10_fi_002_temp_tete_c101'],
    '10PI002': ['c105_10_pi_002_press_c105'],
    '10PI053': ['c_106_10_pi_053_press_c106'],
    '10PI008': ['c141_10_pi_008_vide_z_flash'],
    '10FC036': ['empty_category_debit_h20_g122'],
    '17PC022.MEAS': ['c171_17_pc_022_press_tete_c171'],
    '17TC017.MEAS': ['c171_17_tc_017_temp_tete_c171'],
    '80PI006': ['merox_80_pi_006_press_sortie_merox'],
    '80FI002': ['merox_80_fi_002_debit_chrge_merox'],
}


def seed_tags(apps, schema_editor):
    Ip21TagConfig = apps.get_model('tags_ip21', 'Ip21TagConfig')

    # Production
    for ip21_tag, slugs in _TAG_TO_PRODUCTION_SLUG.items():
        for slug in slugs:
            field_key = _PRODUCTION_SLUG_TO_FK.get(slug)
            if field_key:
                Ip21TagConfig.objects.get_or_create(
                    feuille_id='production-valeur-electricite',
                    field_key=field_key,
                    defaults={'source': 'ip21', 'ip21_tag': ip21_tag},
                )

    # ATM/Merox
    for ip21_tag, slugs in _TAG_TO_ATM_MEROX_SLUG.items():
        for slug in slugs:
            field_key = _ATM_MEROX_SLUG_TO_FK.get(slug)
            if field_key:
                Ip21TagConfig.objects.get_or_create(
                    feuille_id='atm-merox-preflash',
                    field_key=field_key,
                    defaults={'source': 'ip21', 'ip21_tag': ip21_tag},
                )


def unseed_tags(apps, schema_editor):
    Ip21TagConfig = apps.get_model('tags_ip21', 'Ip21TagConfig')
    Ip21TagConfig.objects.filter(
        feuille_id__in=['production-valeur-electricite', 'atm-merox-preflash']
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('tags_ip21', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_tags, reverse_code=unseed_tags),
    ]
