from django.db import models

"""
Modèle pour le tableau « Production » (Valeur / Électricité).

Une entrée = une date et un créneau horaire (7h, 11h, 15h, 19h, 23h, 3h),
avec une valeur pour chaque colonne du tableau (catégorie_sous-ligne = clé frontend).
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

# Colonnes : slug technique (nom du champ) -> clé frontend (category_subRow)
# Ordre = FO D349, D362, H 341, Autres producteurs, H302, eau traitée, AIR/EAU REF, production electrique
COLUMN_SLUGS = [
    'fo_d349_30lj002',
    'fo_d349_30tc002',
    'd362_37_li_018_niveau_d362',
    'h_341_30f1012',
    'h_341_30a1002_o2_fumees_chem',
    'autres_producteurs_20fi1052_debit_vap_d242',
    'autres_producteurs_10fi1052_debit_vap_e143',
    'valeur_30pi027_press_reseau_10b',
    'valeur_30pi050_press_reseau_6b',
    'valeur_10ti193_t_vap_sortie_surch_f101',
    'h302_30fi005_debit_vap_h_302',
    'h302_30qi004_o2_fumees_chen',
    'eau_traitee_debit_permo_a',
    'eau_traitee_debit_permo_b',
    'eau_traitee_niveau_t341',
    'air_eau_ref_press_air_instrum_30_pi_040',
    'air_eau_ref_lancement_30pi_068',
    'air_eau_ref_debit_eau_refroidissement_30_fi_036',
    'air_eau_ref_t_eau_circulation_retour_30_ti_014',
    'production_electrique_charge',
    'production_electrique_intensite',
    'production_electrique_frequence',
    'production_electrique_s1',
    'production_electrique_s2',
    'production_electrique_s3',
    'production_electrique_s4',
    'production_electrique_s5',
    'production_electrique_j351',
    'production_electrique_j352',
    'production_electrique_j355',
]

# Clé exacte attendue par le frontend (category_subRow)
COLUMN_FRONTEND_KEYS = [
    'FO D349_30LJ002',
    'FO D349_30TC002',
    'D362_37 LI 018 NIVEAU  D362',
    'H 341_30F1012',
    'H 341_30A1002 O2 Fumées Chem',
    'Autres producteurs_20FI1052 Débit Vap D242',
    'Autres producteurs_10FI1052 Débit Vap E143',
    'valeur_30PI027 Press Reseau 10B',
    'valeur_30PI050 Press Reseau 6B',
    'valeur_10TI193 T°Vap Sortie Surch F101',
    'H302_30FI005 Débit vap H 302',
    'H302_30QI004 O2 Fumées Chen',
    'eau traitée_Débit Permo A',
    'eau traitée_Débit Permo B',
    'eau traitée_Niveau T341',
    'AIR/EAU REF_Press AIR instrum 30 PI 040',
    'AIR/EAU REF_Lancement 30PI 068',
    'AIR/EAU REF_Débit eau refroidissement 30 FI 036',
    'AIR/EAU REF_T° eau circulation retour 30 TI 014',
    'production electrique_Charge',
    'production electrique_Intensité',
    'production electrique_Fréquence',
    'production electrique_S1',
    'production electrique_S2',
    'production electrique_S3',
    'production electrique_S4',
    'production electrique_S5',
    'production electrique_J351',
    'production electrique_J352',
    'production electrique_J355',
]

SLUG_TO_FRONTEND_KEY = dict(zip(COLUMN_SLUGS, COLUMN_FRONTEND_KEYS))
FRONTEND_KEY_TO_SLUG = {v: k for k, v in SLUG_TO_FRONTEND_KEY.items()}


def _float_field():
    """Champ numérique pour les valeurs (graphiques). Null = non renseigné."""
    return models.FloatField(null=True, blank=True)


class ProductionPoint(models.Model):
    """
    Une entrée = une date + un créneau (7h, 11h, 15h, 19h, 23h, 3h),
    avec une valeur numérique pour chaque colonne du tableau Production.
    """

    date = models.DateField(db_index=True)
    hour = models.CharField(
        max_length=4,
        choices=HOUR_CHOICES,
        default=HOUR_7H,
        verbose_name='Créneau horaire',
    )

    # Un champ par colonne (slug = nom du champ) — nombres uniquement pour les graphiques
    fo_d349_30lj002 = _float_field()
    fo_d349_30tc002 = _float_field()
    d362_37_li_018_niveau_d362 = _float_field()
    h_341_30f1012 = _float_field()
    h_341_30a1002_o2_fumees_chem = _float_field()
    autres_producteurs_20fi1052_debit_vap_d242 = _float_field()
    autres_producteurs_10fi1052_debit_vap_e143 = _float_field()
    valeur_30pi027_press_reseau_10b = _float_field()
    valeur_30pi050_press_reseau_6b = _float_field()
    valeur_10ti193_t_vap_sortie_surch_f101 = _float_field()
    h302_30fi005_debit_vap_h_302 = _float_field()
    h302_30qi004_o2_fumees_chen = _float_field()
    eau_traitee_debit_permo_a = _float_field()
    eau_traitee_debit_permo_b = _float_field()
    eau_traitee_niveau_t341 = _float_field()
    air_eau_ref_press_air_instrum_30_pi_040 = _float_field()
    air_eau_ref_lancement_30pi_068 = _float_field()
    air_eau_ref_debit_eau_refroidissement_30_fi_036 = _float_field()
    air_eau_ref_t_eau_circulation_retour_30_ti_014 = _float_field()
    production_electrique_charge = _float_field()
    production_electrique_intensite = _float_field()
    production_electrique_frequence = _float_field()
    production_electrique_s1 = _float_field()
    production_electrique_s2 = _float_field()
    production_electrique_s3 = _float_field()
    production_electrique_s4 = _float_field()
    production_electrique_s5 = _float_field()
    production_electrique_j351 = _float_field()
    production_electrique_j352 = _float_field()
    production_electrique_j355 = _float_field()

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['date', 'hour']
        constraints = [
            models.UniqueConstraint(
                fields=['date', 'hour'],
                name='unique_production_point_date_hour',
            )
        ]
        verbose_name = 'Point Production'
        verbose_name_plural = 'Points Production'

    def __str__(self):
        return f'{self.date} {self.get_hour_display()}'
