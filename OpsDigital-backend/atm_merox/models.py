from django.db import models

"""
Modèle pour le tableau « Atm/merox & pré flash ».

Une entrée = une date et un créneau horaire (7h, 11h, 15h, 19h, 23h, 3h),
avec une valeur numérique pour chaque indicateur (colonnes du tableau).
Le frontend utilise hour = "7h", "11h", ... et values keys = "Category_SubRow" (ou "__empty___SubRow").
"""

# Créneaux (format frontend : "7h", "11h", ...)
HOUR_CHOICES = [
    ('7h', '7h'),
    ('11h', '11h'),
    ('15h', '15h'),
    ('19h', '19h'),
    ('23h', '23h'),
    ('3h', '3h'),
]
HOUR_KEYS = ['7h', '11h', '15h', '19h', '23h', '3h']

# Paires (slug champ DB, clé frontend exacte) — ordre = catégories frontend
INDICATOR_SLUGS_AND_KEYS = [
    ('charge_brut_pres_entree_unite', 'Charge brut_Pres° Entrée UNITE'),
    ('charge_brut_17_ft_001_debit_charge', 'Charge brut_17 FT 001 Débit charge'),
    ('i_train_brut_10_pc_022_pression_d120', "I° Train Brut_10 PC 022 Préssion D120"),
    ('i_train_brut_10_ti_062_t_entree_d120', "I° Train Brut_10 TI 062 T° Entrée D120"),
    ('d120_10_kdi_029_niv_eau_d120', 'D120_10 KDI 029 Niv Eau D120'),
    ('four_f171_17_tc_025_transfert_f_171', 'FOUR F171_17 TC 025 Transfert F 171'),
    ('four_f171_17_tt_631_t_fumee_f_171', 'FOUR F171_17 TT 631 T° FUMEE F 171'),
    ('four_f141_10_ti_055_t_fumee_hautrad_f_141', 'FOUR F141_10 TI 055 T° Fumée HAUTRAD F 141'),
    ('four_f141_10_ti_040_t_transf_f_141', 'FOUR F141_10 TI 040 T° Transf F 141'),
    ('four_f_101_10_ti_086_t_entree_brut_f_101', 'FOUR F 101_10 TI 086 T° Entrée Brut F 101'),
    ('four_f_101_10_ti_001_t_transf_f101', 'FOUR F 101_10 TI 001 T° Transf F101'),
    ('four_f_101_10_fi_002_fumee_rad_f101', 'FOUR F 101_10 FI 002 Fumée Rad F101'),
    ('four_f_101_10_fi_027_a_passe_a', 'FOUR F 101_10 FI 027 A passe A'),
    ('four_f_101_10_fi_027_b_passe_b', 'FOUR F 101_10 FI 027 B passe B'),
    ('four_f_101_10_fi_027_c_passe_c', 'FOUR F 101_10 FI 027 C passe C'),
    ('four_f_101_10_fi_027_d_passe_d', 'FOUR F 101_10 FI 027 D passe D'),
    ('c101_10_pi_001_press_tete_c101', 'C101_10 PI 001 press Tete C101'),
    ('c101_10_fi_002_temp_tete_c101', 'C101_10 FI 002 Temp Tete C101'),
    ('c101_amime_neut_c101', 'C101_Amime Neut --> C101'),
    ('c101_amime_film_c101', 'C101_Amime Film --> C101'),
    ('c101_ph_eau_d_102', 'C101_PH EAU D 102'),
    ('c105_10_pi_002_press_c105', 'C105_10 PI 002 Press C105'),
    ('c105_amime_film_c105', 'C105_Amime Film --> C105'),
    ('c_106_10_pi_053_press_c106', 'C 106_10 PI 053 Press C106'),
    ('c114_ph_eau_d_141', 'C114_PH EAU D 141'),
    ('c141_10_pi_008_vide_z_flash', 'C141_10 PI 008 Vide Z Flash'),
    ('c141_amime_neut_c141', 'C141_Amime Neut --> C141'),
    ('c141_amime_film_c141', 'C141_Amime Film --> C141'),
    ('c171_amime_film_c171', 'C171_Amime Film --> C171'),
    ('c171_amime_neut_c171', 'C171_Amime Neut --> C171'),
    ('c171_17_pc_022_press_tete_c171', 'C171_17 PC 022 Press Tete C171'),
    ('c171_17_tc_017_temp_tete_c171', 'C171_17 TC 017 Temp Tete C171'),
    ('c171_ph_eau_d_171', 'C171_PH EAU D 171'),
    ('merox_80_pi_006_press_sortie_merox', 'MEROX_80 PI 006 Press Sortie MEROX'),
    ('merox_pct_pompe_sode_3_b', 'MEROX_% Pompe Sode 3°B'),
    ('merox_80_fi_002_debit_chrge_merox', 'MEROX_80 FI 002 DEBIT CHRGE MEROX'),
    ('dope_injection_dope_go', 'DOPE_Injection Dope GO'),
    ('dope_injection_dope_fo', 'DOPE_Injection Dope FO'),
    ('empty_category_debit_h20_g122', '__empty___DEBIT H20 G122'),
]

INDICATOR_SLUGS = [s for s, _ in INDICATOR_SLUGS_AND_KEYS]
INDICATOR_FRONTEND_KEYS = [k for _, k in INDICATOR_SLUGS_AND_KEYS]
SLUG_TO_FRONTEND_KEY = dict(INDICATOR_SLUGS_AND_KEYS)
FRONTEND_KEY_TO_SLUG = {v: k for k, v in SLUG_TO_FRONTEND_KEY.items()}


def _float_field():
    """Champ numérique pour les valeurs (graphiques). Null = non renseigné."""
    return models.FloatField(null=True, blank=True)


class AtmMeroxPoint(models.Model):
    """
    Une entrée = une date + un créneau (7h, 11h, 15h, 19h, 23h, 3h),
    avec une valeur numérique pour chaque indicateur du tableau Atm/merox & pré flash.
    """

    date = models.DateField(db_index=True)
    hour = models.CharField(
        max_length=4,
        choices=HOUR_CHOICES,
        default='7h',
        verbose_name='Créneau horaire',
    )

    # Un champ par indicateur (slug = nom du champ)
    charge_brut_pres_entree_unite = _float_field()
    charge_brut_17_ft_001_debit_charge = _float_field()
    i_train_brut_10_pc_022_pression_d120 = _float_field()
    i_train_brut_10_ti_062_t_entree_d120 = _float_field()
    d120_10_kdi_029_niv_eau_d120 = _float_field()
    four_f171_17_tc_025_transfert_f_171 = _float_field()
    four_f171_17_tt_631_t_fumee_f_171 = _float_field()
    four_f141_10_ti_055_t_fumee_hautrad_f_141 = _float_field()
    four_f141_10_ti_040_t_transf_f_141 = _float_field()
    four_f_101_10_ti_086_t_entree_brut_f_101 = _float_field()
    four_f_101_10_ti_001_t_transf_f101 = _float_field()
    four_f_101_10_fi_002_fumee_rad_f101 = _float_field()
    four_f_101_10_fi_027_a_passe_a = _float_field()
    four_f_101_10_fi_027_b_passe_b = _float_field()
    four_f_101_10_fi_027_c_passe_c = _float_field()
    four_f_101_10_fi_027_d_passe_d = _float_field()
    c101_10_pi_001_press_tete_c101 = _float_field()
    c101_10_fi_002_temp_tete_c101 = _float_field()
    c101_amime_neut_c101 = _float_field()
    c101_amime_film_c101 = _float_field()
    c101_ph_eau_d_102 = _float_field()
    c105_10_pi_002_press_c105 = _float_field()
    c105_amime_film_c105 = _float_field()
    c_106_10_pi_053_press_c106 = _float_field()
    c114_ph_eau_d_141 = _float_field()
    c141_10_pi_008_vide_z_flash = _float_field()
    c141_amime_neut_c141 = _float_field()
    c141_amime_film_c141 = _float_field()
    c171_amime_film_c171 = _float_field()
    c171_amime_neut_c171 = _float_field()
    c171_17_pc_022_press_tete_c171 = _float_field()
    c171_17_tc_017_temp_tete_c171 = _float_field()
    c171_ph_eau_d_171 = _float_field()
    merox_80_pi_006_press_sortie_merox = _float_field()
    merox_pct_pompe_sode_3_b = _float_field()
    merox_80_fi_002_debit_chrge_merox = _float_field()
    dope_injection_dope_go = _float_field()
    dope_injection_dope_fo = _float_field()
    empty_category_debit_h20_g122 = _float_field()

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['date', 'hour']
        constraints = [
            models.UniqueConstraint(
                fields=['date', 'hour'],
                name='unique_atmmerox_point_date_hour',
            )
        ]
        verbose_name = 'Point Atm/Merox'
        verbose_name_plural = 'Points Atm/Merox & pré flash'

    def __str__(self):
        return f'{self.date} {self.hour}'
