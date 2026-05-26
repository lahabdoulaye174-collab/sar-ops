from django.db import models

"""
Modèle pour le tableau « Compresseur K 245 ».

Une entrée = une date et un créneau horaire (7h, 11h, 15h, 19h, 23h, 3h),
avec une valeur numérique pour chaque indicateur (colonnes du tableau).
Format frontend : hour = h7/h11/…, values = { "huile_t.h 27 tt 146": "...", ... }.
"""

# Créneaux (même que Réformateur)
HOUR_7H = 'h7'
HOUR_11H = 'h11'
HOUR_15H = 'h15'
HOUR_19H = 'h19'
HOUR_23H = 'h23'
HOUR_3H = 'h3'

HOUR_CHOICES = [
    (HOUR_7H, '7h'),
    (HOUR_11H, '11h'),
    (HOUR_15H, '15h'),
    (HOUR_19H, '19h'),
    (HOUR_23H, '23h'),
    (HOUR_3H, '3h'),
]
HOUR_KEYS = [HOUR_7H, HOUR_11H, HOUR_15H, HOUR_19H, HOUR_23H, HOUR_3H]

# Paires (slug champ DB, clé frontend exacte category_subRow)
INDICATOR_SLUGS_AND_KEYS = [
    ('huile_t_h_27_tt_146', 'huile_t.h 27 tt 146'),
    ('huile_p_h_27_pt_136_a_b', 'huile_p.h 27 pt 136 a/b'),
    ('huile_p_filtre_27_pdt_147', 'huile_p.filtre 27 pdt 147'),
    ('eau_eau_24_ti_155', 'eau_eau 24 ti 155'),
    ('eau_eau_27_pi_157', 'eau_eau 27 pi 157'),
    ('hydrogene_p_asp_27_pt_100_a_b', 'hydrogene_p.asp 27 pt 100 a/b'),
    ('hydrogene_p_ref_27_pt_101_a_b', 'hydrogene_p.ref 27 pt 101 a/b'),
    ('hydrogene_t_de_ch_b_27_ti_104_a_b', 'hydrogene_t° de ch b 27 ti 104 a/b'),
    ('hydrogene_t_de_ch_b_27_ti_105_a_b', 'hydrogene_t° de ch b 27 ti 105 a/b'),
    ('hydrogene_pct_charge_comp', 'hydrogene_% charge comp'),
    ('azote_n_cadre', 'azote_n° cadre'),
    ('azote_p_n_27_pi_122', 'azote_p.n 27 pi 122'),
    ('azote_p_cadre', 'azote_p cadre'),
    ('air_air_ins_27_pi_180', 'air_air ins 27 pi 180'),
    ('air_palier_comp_27_ti_117', 'air_palier comp 27 ti 117'),
    ('air_palier_comp_27_ti_118', 'air_palier comp 27 ti 118'),
    ('air_t_palier_cne_27_ti_116', 'air_t.palier cne 27 ti 116'),
    ('air_t_palier_ce_27_ti_112', 'air_t.palier ce 27 ti 112'),
    ('consommation_consom_go_d202', 'consommation_consom go d202'),
    ('consommation_consom_go_d314b', 'consommation_consom go d314b'),
    ('consommation_consom_fo_d349', 'consommation_consom fo d349'),
    ('consommation_consom_fo_d362', 'consommation_consom fo d362'),
    ('consommation_consom_eb_th', 'consommation_consom eb th'),
    ('cotes_cote_d_202', 'cotes_cote d 202'),
    ('cotes_cote_d350', 'cotes_cote d350'),
]

INDICATOR_SLUGS = [s for s, _ in INDICATOR_SLUGS_AND_KEYS]
SLUG_TO_FRONTEND_KEY = dict(INDICATOR_SLUGS_AND_KEYS)
FRONTEND_KEY_TO_SLUG = {v: k for k, v in SLUG_TO_FRONTEND_KEY.items()}


def _float_field():
    """Champ numérique pour les valeurs (graphiques). Null = non renseigné."""
    return models.FloatField(null=True, blank=True)


class CompresseurK245Point(models.Model):
    """
    Une entrée = une date + un créneau (h7, h11, h15, h19, h23, h3),
    avec une valeur numérique pour chaque indicateur du tableau Compresseur K 245.
    """

    date = models.DateField(db_index=True)
    hour = models.CharField(
        max_length=4,
        choices=HOUR_CHOICES,
        default=HOUR_7H,
        verbose_name='Créneau horaire',
    )

    huile_t_h_27_tt_146 = _float_field()
    huile_p_h_27_pt_136_a_b = _float_field()
    huile_p_filtre_27_pdt_147 = _float_field()
    eau_eau_24_ti_155 = _float_field()
    eau_eau_27_pi_157 = _float_field()
    hydrogene_p_asp_27_pt_100_a_b = _float_field()
    hydrogene_p_ref_27_pt_101_a_b = _float_field()
    hydrogene_t_de_ch_b_27_ti_104_a_b = _float_field()
    hydrogene_t_de_ch_b_27_ti_105_a_b = _float_field()
    hydrogene_pct_charge_comp = _float_field()
    azote_n_cadre = _float_field()
    azote_p_n_27_pi_122 = _float_field()
    azote_p_cadre = _float_field()
    air_air_ins_27_pi_180 = _float_field()
    air_palier_comp_27_ti_117 = _float_field()
    air_palier_comp_27_ti_118 = _float_field()
    air_t_palier_cne_27_ti_116 = _float_field()
    air_t_palier_ce_27_ti_112 = _float_field()
    consommation_consom_go_d202 = _float_field()
    consommation_consom_go_d314b = _float_field()
    consommation_consom_fo_d349 = _float_field()
    consommation_consom_fo_d362 = _float_field()
    consommation_consom_eb_th = _float_field()
    cotes_cote_d_202 = _float_field()
    cotes_cote_d350 = _float_field()

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['date', 'hour']
        constraints = [
            models.UniqueConstraint(
                fields=['date', 'hour'],
                name='unique_compresseur_k245_point_date_hour',
            )
        ]
        verbose_name = 'Point Compresseur K 245'
        verbose_name_plural = 'Points Compresseur K 245'

    def __str__(self):
        return f'{self.date} {self.get_hour_display()}'
