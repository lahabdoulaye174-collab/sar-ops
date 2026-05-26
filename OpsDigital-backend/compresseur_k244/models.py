from django.db import models

"""
Modèle pour le tableau « Compresseur K 244 ».

Une entrée = une date et un créneau horaire (7h, 11h, 15h, 19h, 23h, 3h),
avec une valeur numérique pour chaque indicateur (colonnes du tableau).
Format frontend : hour = h7/h11/…, values = { "huile_pression hrefp": "...", ... }.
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
    ('huile_pression_hrefp', 'huile_pression hrefp'),
    ('huile_pi_104_h_ph_graissage', 'huile_pi 104 h ph graissage'),
    ('huile_press_diff_filtres_pdi_101', 'huile_press diff filtres pdi 101'),
    ('huile_t_h_ref_pompe', 'huile_t°h ref pompe'),
    ('eau_t_sortie_certp', 'eau_t° sortie certp'),
    ('eau_t_eau_refrig_sud', 'eau_t°eau refrig sud'),
    ('eau_t_eau_refrig_nord', 'eau_t°eau refrig nord'),
    ('hydrogene_pi_101_press_asp_gaz', 'hydrogene_pi 101 press asp gaz'),
    ('hydrogene_pi_102_press_asp_gaz', 'hydrogene_pi 102 press asp gaz'),
    ('hydrogene_t_102_ref_ligne_nord', 'hydrogene_t° 102 ref ligne nord'),
    ('hydrogene_t_103_ref_ligne_sud', 'hydrogene_t° 103 ref ligne sud'),
    ('hydrogene_t_101_t_aspirat', 'hydrogene_t° 101 t° aspirat°'),
    ('hydrogene_t_104_temp_palier_carter', 'hydrogene_t° 104 temp palier carter'),
    ('hydrogene_temp_palier_volant_ti_105', 'hydrogene_temp palier volant ti 105'),
    ('hydrogene_pct_charge_compress', 'hydrogene_%charge compress'),
    ('azote_pr_n2_av_detendeur', 'azote_pr n2 av détendeur'),
    ('azote_pr_n2_ap_detendeur', 'azote_pr n2 ap détendeur'),
    ('azote_debit_n2_rotametre', 'azote_débit n2 rotametre'),
    ('azote_pression_cadre_n2', 'azote_pression cadre n2'),
    ('air_pr_air_demarrage', 'air_pr air demarrage'),
    ('air_pr_clapets', 'air_pr --> clapets'),
    ('moteur_k244_vitesse', 'moteur k244_vitesse'),
    ('moteur_k244_pr_h_m', 'moteur k244_pr-h-m'),
    ('moteur_k244_t_h_m', 'moteur k244_t°-h-m'),
    ('moteur_k244_t_eau_mot', 'moteur k244_t° eau Mot'),
    ('moteur_k244_pr_air_turb_gauche', 'moteur k244_Pr Air turb gauche'),
    ('moteur_k244_pr_air_turb_droite', 'moteur k244_Pr Air turb droite'),
    ('moteur_k244_t_fumees_vent_turb_echap_apres_turbo', 'moteur k244_t° fumées vent turb echap apres turbo'),
    ('moteur_k244_t_echap_gauche', 'moteur k244_t° echap gauche'),
    ('moteur_k244_t_echap_droite', 'moteur k244_t° echap droite'),
]

INDICATOR_SLUGS = [s for s, _ in INDICATOR_SLUGS_AND_KEYS]
SLUG_TO_FRONTEND_KEY = dict(INDICATOR_SLUGS_AND_KEYS)
FRONTEND_KEY_TO_SLUG = {v: k for k, v in SLUG_TO_FRONTEND_KEY.items()}


def _float_field():
    """Champ numérique pour les valeurs (graphiques). Null = non renseigné."""
    return models.FloatField(null=True, blank=True)


class CompresseurK244Point(models.Model):
    """
    Une entrée = une date + un créneau (h7, h11, h15, h19, h23, h3),
    avec une valeur numérique pour chaque indicateur du tableau Compresseur K 244.
    """

    date = models.DateField(db_index=True)
    hour = models.CharField(
        max_length=4,
        choices=HOUR_CHOICES,
        default=HOUR_7H,
        verbose_name='Créneau horaire',
    )

    huile_pression_hrefp = _float_field()
    huile_pi_104_h_ph_graissage = _float_field()
    huile_press_diff_filtres_pdi_101 = _float_field()
    huile_t_h_ref_pompe = _float_field()
    eau_t_sortie_certp = _float_field()
    eau_t_eau_refrig_sud = _float_field()
    eau_t_eau_refrig_nord = _float_field()
    hydrogene_pi_101_press_asp_gaz = _float_field()
    hydrogene_pi_102_press_asp_gaz = _float_field()
    hydrogene_t_102_ref_ligne_nord = _float_field()
    hydrogene_t_103_ref_ligne_sud = _float_field()
    hydrogene_t_101_t_aspirat = _float_field()
    hydrogene_t_104_temp_palier_carter = _float_field()
    hydrogene_temp_palier_volant_ti_105 = _float_field()
    hydrogene_pct_charge_compress = _float_field()
    azote_pr_n2_av_detendeur = _float_field()
    azote_pr_n2_ap_detendeur = _float_field()
    azote_debit_n2_rotametre = _float_field()
    azote_pression_cadre_n2 = _float_field()
    air_pr_air_demarrage = _float_field()
    air_pr_clapets = _float_field()
    moteur_k244_vitesse = _float_field()
    moteur_k244_pr_h_m = _float_field()
    moteur_k244_t_h_m = _float_field()
    moteur_k244_t_eau_mot = _float_field()
    moteur_k244_pr_air_turb_gauche = _float_field()
    moteur_k244_pr_air_turb_droite = _float_field()
    moteur_k244_t_fumees_vent_turb_echap_apres_turbo = _float_field()
    moteur_k244_t_echap_gauche = _float_field()
    moteur_k244_t_echap_droite = _float_field()

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['date', 'hour']
        constraints = [
            models.UniqueConstraint(
                fields=['date', 'hour'],
                name='unique_compresseur_k244_point_date_hour',
            )
        ]
        verbose_name = 'Point Compresseur K 244'
        verbose_name_plural = 'Points Compresseur K 244'

    def __str__(self):
        return f'{self.date} {self.get_hour_display()}'
