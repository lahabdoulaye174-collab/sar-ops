"""
Modèle pour le tableau « Analyses du laboratoire ».

Une entrée = un produit (ex. essence leger) pour une date et un créneau (7h/15h/23h),
avec les 18 mesures analysées (densité à 15°, tv, viscosité, …) en valeur numérique.
En admin : on voit les 14 produits ; en cliquant sur un produit, on saisit date, créneau et les 18 mesures.
"""
from django.db import models

# Créneaux de prélèvement
CRENEAU_7H = 'h7'
CRENEAU_15H = 'h15'
CRENEAU_23H = 'h23'
CRENEAU_CHOICES = [
    (CRENEAU_7H, '7h'),
    (CRENEAU_15H, '15h'),
    (CRENEAU_23H, '23h'),
]
HOUR_KEYS = [CRENEAU_7H, CRENEAU_15H, CRENEAU_23H]

# Produits (valeur, libellé affiché en admin)
PRODUCT_CHOICES = [
    ('essence_leger', 'essence leger'),
    ('essence_totale', 'essence totale'),
    ('naphta', 'naphta'),
    ('kerosene', 'kérosene'),
    ('go_atm', 'go atm'),
    ('go_sv', 'go s/v'),
    ('go_total', 'go total'),
    ('go_de_tete', 'go de tete'),
    ('go_lourd', 'go lourd'),
    ('residu_sv', 'residu s/v'),
    ('residu_atm', 'residu atm'),
    ('reformat', 'reformat'),
    ('g201', 'g201'),
    ('g202', 'g202'),
]
PRODUCT_FIELD_NAMES = [c[0] for c in PRODUCT_CHOICES]
PRODUCT_LABELS = dict(PRODUCT_CHOICES)

# Clés frontend (camelCase) pour l'API
PRODUCT_KEYS = [
    'essenceLeger', 'essenceTotale', 'naphta', 'kerosene', 'goAtm', 'goSv',
    'goTotal', 'goDeTete', 'goLourd', 'residuSv', 'residuAtm', 'reformat', 'g201', 'g202',
]
PRODUCT_FIELD_TO_KEY = dict(zip(PRODUCT_FIELD_NAMES, PRODUCT_KEYS))

# Mesures analysées (slug -> libellé)
MEASURE_SLUGS = [
    'densite_15', 'tv', 'viscosite', 'flash', 'pi',
    'pct_5', 'pct_10', 'pct_20', 'pct_50', 'pct_90', 'pct_95',
    'pf', 'pct_dist', 'residu', 'congel', 'p_trouble', 'couleur', 'cetane',
]
MEASURE_LABELS = {
    'densite_15': 'Densité à 15°',
    'tv': 'TV',
    'viscosite': 'Viscosité',
    'flash': 'Flash',
    'pi': 'PI',
    'pct_5': '5%',
    'pct_10': '10%',
    'pct_20': '20%',
    'pct_50': '50%',
    'pct_90': '90%',
    'pct_95': '95%',
    'pf': 'PF',
    'pct_dist': '%dist',
    'residu': 'Résidu',
    'congel': 'Congel',
    'p_trouble': 'P° trouble',
    'couleur': 'Couleur',
    'cetane': 'Cétane',
}


def _float_field(**kwargs):
    """Champ numérique pour les mesures. Null = non renseigné."""
    return models.FloatField(null=True, blank=True, **kwargs)


class AnalyseLaboratoire(models.Model):
    """
    Une entrée = un produit pour une date et un créneau, avec les 18 mesures numériques.
    Ex. : essence leger, 17/02/2026, 7h, puis densité à 15°=…, tv=…, etc.
    """
    product = models.CharField(
        max_length=30,
        choices=PRODUCT_CHOICES,
        verbose_name='Produit',
    )
    date = models.DateField(db_index=True)
    creneau = models.CharField(
        max_length=5,
        choices=CRENEAU_CHOICES,
        default=CRENEAU_7H,
        verbose_name='Heure de prélèvement',
    )

    # 18 champs de mesure (libellés dans MEASURE_LABELS)
    densite_15 = _float_field(verbose_name='Densité à 15°')
    tv = _float_field(verbose_name='TV')
    viscosite = _float_field(verbose_name='Viscosité')
    flash = _float_field(verbose_name='Flash')
    pi = _float_field(verbose_name='PI')
    pct_5 = _float_field(verbose_name='5%')
    pct_10 = _float_field(verbose_name='10%')
    pct_20 = _float_field(verbose_name='20%')
    pct_50 = _float_field(verbose_name='50%')
    pct_90 = _float_field(verbose_name='90%')
    pct_95 = _float_field(verbose_name='95%')
    pf = _float_field(verbose_name='PF')
    pct_dist = _float_field(verbose_name='%dist')
    residu = _float_field(verbose_name='Résidu')
    congel = _float_field(verbose_name='Congel')
    p_trouble = _float_field(verbose_name='P° trouble')
    couleur = _float_field(verbose_name='Couleur')
    cetane = _float_field(verbose_name='Cétane')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['product', 'date', 'creneau']
        constraints = [
            models.UniqueConstraint(
                fields=['product', 'date', 'creneau'],
                name='unique_analyse_labo_product_date_creneau'
            )
        ]
        indexes = [
            models.Index(fields=['date', 'creneau'], name='analyse_labo_date_creneau_idx'),
        ]
        verbose_name = 'Analyse laboratoire'
        verbose_name_plural = 'Analyses du laboratoire'

    def __str__(self):
        return f'{self.get_product_display()} — {self.date} ({self.get_creneau_display()})'
