from django.db import models

"""
Modèle pour le tableau « Réformateur catalytique ».

Une entrée = une date et un créneau horaire (7h, 11h, 15h, 19h, 23h, 3h),
avec une valeur pour chaque indicateur (colonnes du tableau).
"""

# Créneaux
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


# Indicateurs (slug technique -> libellé affiché côté frontend)
INDICATOR_SLUGS = [
    'pretraitement_20fi_011_charge_hdt',
    'pretraitement_20fr_003_h_d203',
    'pretraitement_20ti_004_chauffe_d203',
    'pretraitement_taux_couverture_d203',
    'pretraitement_20fr_009_strip_c201',
    'pretraitement_20pdi_044_delta_p_d203',
    'pretraitement_niveau_d214_20li_007',
    'reactionnelle_20fr_002_charge_n_reforming',
    'reactionnelle_20fr_035_debit_gaz_recv',
    'reactionnelle_20tc_002_transfert_f241',
    'reactionnelle_20pdi_106_delta_t_d204',
    'reactionnelle_20tc_001_transfert_f201',
    'reactionnelle_20tdi_107_delta_t_d205',
    'reactionnelle_20tc_092_transfert_f202',
    'reactionnelle_20tdi_108_delta_t_d206',
    'reactionnelle_20li_003_niv_d241',
    'reactionnelle_densite_shilling',
    'reactionnelle_pct_h2',
    'reactionnelle_taux_h2_hc',
    'reactionnelle_no_reformat',
    'reactionnelle_debit_ccl4',
    'reactionnelle_20tc_105_transfert_f203',
    'reactionnelle_niveau_d213',
]

INDICATOR_LABELS = {
    'pretraitement_20fi_011_charge_hdt': '20FI 011 Charge HDT',
    'pretraitement_20fr_003_h_d203': '20FR 003 H --> D203',
    'pretraitement_20ti_004_chauffe_d203': '20TI 004 Chauffe D203',
    'pretraitement_taux_couverture_d203': 'Taux couverture D203',
    'pretraitement_20fr_009_strip_c201': '20FR 009 Strip c201',
    'pretraitement_20pdi_044_delta_p_d203': '20PDI 044 Δ P D203',
    'pretraitement_niveau_d214_20li_007': 'Niveau D214 20LI 007',
    'reactionnelle_20fr_002_charge_n_reforming': '20FR 002 Charge N Réforming',
    'reactionnelle_20fr_035_debit_gaz_recv': '20FR 035 Débit Gaz recv',
    'reactionnelle_20tc_002_transfert_f241': '20TC 002 Transfert F241',
    'reactionnelle_20pdi_106_delta_t_d204': '20PDI 106 Δ T D204',
    'reactionnelle_20tc_001_transfert_f201': '20TC 001 Transfert F201',
    'reactionnelle_20tdi_107_delta_t_d205': '20TDI 107 Δ T D205',
    'reactionnelle_20tc_092_transfert_f202': '20TC 092 Transfert F202',
    'reactionnelle_20tdi_108_delta_t_d206': '20TDI 108  Δ T D206',
    'reactionnelle_20li_003_niv_d241': '20LI 003 Niv D241',
    'reactionnelle_densite_shilling': 'Densité Shilling',
    'reactionnelle_pct_h2': '%H2',
    'reactionnelle_taux_h2_hc': 'Taux H2/HC',
    'reactionnelle_no_reformat': 'NO Réformat',
    'reactionnelle_debit_ccl4': 'débit ccl4',
    'reactionnelle_20tc_105_transfert_f203': '20 TC 105 Transfert F 203',
    'reactionnelle_niveau_d213': 'niveau d213',
}


def _float_field():
    """Champ numérique pour les valeurs (graphiques). Null = non renseigné."""
    return models.FloatField(null=True, blank=True)


class ReformateurPoint(models.Model):
    """
    Une entrée = une date + un créneau (7h, 11h, 15h, 19h, 23h, 3h),
    avec une valeur numérique pour chaque indicateur (colonnes du tableau).
    """

    date = models.DateField(db_index=True)
    hour = models.CharField(
        max_length=4,
        choices=HOUR_CHOICES,
        default=HOUR_7H,
        verbose_name='Créneau horaire',
    )

    # Un champ par indicateur (libellés dans INDICATOR_LABELS) — nombres uniquement pour les graphiques
    pretraitement_20fi_011_charge_hdt = _float_field()
    pretraitement_20fr_003_h_d203 = _float_field()
    pretraitement_20ti_004_chauffe_d203 = _float_field()
    pretraitement_taux_couverture_d203 = _float_field()
    pretraitement_20fr_009_strip_c201 = _float_field()
    pretraitement_20pdi_044_delta_p_d203 = _float_field()
    pretraitement_niveau_d214_20li_007 = _float_field()

    reactionnelle_20fr_002_charge_n_reforming = _float_field()
    reactionnelle_20fr_035_debit_gaz_recv = _float_field()
    reactionnelle_20tc_002_transfert_f241 = _float_field()
    reactionnelle_20pdi_106_delta_t_d204 = _float_field()
    reactionnelle_20tc_001_transfert_f201 = _float_field()
    reactionnelle_20tdi_107_delta_t_d205 = _float_field()
    reactionnelle_20tc_092_transfert_f202 = _float_field()
    reactionnelle_20tdi_108_delta_t_d206 = _float_field()
    reactionnelle_20li_003_niv_d241 = _float_field()
    reactionnelle_densite_shilling = _float_field()
    reactionnelle_pct_h2 = _float_field()
    reactionnelle_taux_h2_hc = _float_field()
    reactionnelle_no_reformat = _float_field()
    reactionnelle_debit_ccl4 = _float_field()
    reactionnelle_20tc_105_transfert_f203 = _float_field()
    reactionnelle_niveau_d213 = _float_field()

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['date', 'hour']
        constraints = [
            models.UniqueConstraint(
                fields=['date', 'hour'],
                name='unique_reformateur_point_date_hour',
            )
        ]
        verbose_name = 'Point Réformateur'
        verbose_name_plural = 'Points Réformateur catalytique'

    def __str__(self) -> str:
        return f'{self.date} {self.get_hour_display()}'
