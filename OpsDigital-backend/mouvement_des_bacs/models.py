from django.db import models

"""
Modèle pour le tableau « Mouvement des bacs ».

- BacType : types de bacs (T 543, T 544, etc.). À importer / ajouter en admin.
- MouvementBacsPoint : une entrée = date + créneau, avec pour chaque produit
  une valeur numérique et un bac sélectionné (FK vers BacType).
Format frontend : hour, values = { "naphta sesulf": "" }, bacs = { "naphta sesulf": "T 543" }.
"""

# Créneaux (alignés sur le frontend data/mouvementDesBacs.ts : MOUVEMENT_BACS_HOURS)
HOUR_8H = '8h'
HOUR_12H = '12h'
HOUR_16H = '16h'
HOUR_20H = '20h'
HOUR_00H = '00h'
HOUR_04H = '04h'

HOUR_CHOICES = [
    (HOUR_8H, '8h'),
    (HOUR_12H, '12h'),
    (HOUR_16H, '16h'),
    (HOUR_20H, '20h'),
    (HOUR_00H, '00h'),
    (HOUR_04H, '04h'),
]
HOUR_KEYS = [HOUR_8H, HOUR_12H, HOUR_16H, HOUR_20H, HOUR_00H, HOUR_04H]

# Paires (slug champ DB, clé frontend = nom produit)
PRODUCT_SLUGS_AND_KEYS = [
    ('naphta_sesulf', 'naphta sesulf'),
    ('kero_s_merox', 'kero S merox'),
    ('brut_injection', 'brut injection'),
    ('brut', 'brut'),
    ('butane', 'butane'),
    ('essence', 'essence'),
    ('naphta', 'naphta'),
    ('reform_at', 'reform AT'),
    ('kero', 'kéro'),
    ('naphta_charge', 'naphta charge'),
    ('go', 'go'),
    ('go_lourd', 'go lourd'),
    ('residu', 'résidu'),
    ('slop', 'slop'),
    ('go_de_tete', 'go de tete'),
]

PRODUCT_SLUGS = [s for s, _ in PRODUCT_SLUGS_AND_KEYS]
SLUG_TO_FRONTEND_KEY = dict(PRODUCT_SLUGS_AND_KEYS)
FRONTEND_KEY_TO_SLUG = {v: k for k, v in SLUG_TO_FRONTEND_KEY.items()}


def _float_field():
    """Champ numérique pour les valeurs (graphiques). Null = non renseigné."""
    return models.FloatField(null=True, blank=True)


class BacType(models.Model):
    """
    Type de bac (ex. T 543, T 544).
    À importer ou à ajouter via l’admin ; utilisé pour chaque produit dans MouvementBacsPoint.
    """
    name = models.CharField(
        max_length=50,
        unique=True,
        verbose_name='Nom du bac',
        help_text='Ex. T 543, T 544',
    )
    order = models.PositiveSmallIntegerField(
        default=0,
        verbose_name='Ordre d’affichage',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'name']
        verbose_name = 'Type de bac'
        verbose_name_plural = 'Types de bacs'

    def __str__(self):
        return self.name


class MouvementBacsPoint(models.Model):
    """
    Une entrée = une date + un créneau (8h, 12h, …),
    avec pour chaque produit : une valeur numérique et un bac sélectionné (FK BacType).
    """

    date = models.DateField(db_index=True)
    hour = models.CharField(
        max_length=4,
        choices=HOUR_CHOICES,
        default=HOUR_8H,
        verbose_name='Créneau horaire',
    )

    # Valeur numérique par produit (graphiques)
    naphta_sesulf = _float_field()
    kero_s_merox = _float_field()
    brut_injection = _float_field()
    brut = _float_field()
    butane = _float_field()
    essence = _float_field()
    naphta = _float_field()
    reform_at = _float_field()
    kero = _float_field()
    naphta_charge = _float_field()
    go = _float_field()
    go_lourd = _float_field()
    residu = _float_field()
    slop = _float_field()
    go_de_tete = _float_field()

    # Bac sélectionné par produit (null = non renseigné / "—")
    naphta_sesulf_bac = models.ForeignKey(
        BacType, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='+', verbose_name='Bac naphta sesulf',
    )
    kero_s_merox_bac = models.ForeignKey(
        BacType, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='+', verbose_name='Bac kero S merox',
    )
    brut_injection_bac = models.ForeignKey(
        BacType, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='+', verbose_name='Bac brut injection',
    )
    brut_bac = models.ForeignKey(
        BacType, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='+', verbose_name='Bac brut',
    )
    butane_bac = models.ForeignKey(
        BacType, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='+', verbose_name='Bac butane',
    )
    essence_bac = models.ForeignKey(
        BacType, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='+', verbose_name='Bac essence',
    )
    naphta_bac = models.ForeignKey(
        BacType, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='+', verbose_name='Bac naphta',
    )
    reform_at_bac = models.ForeignKey(
        BacType, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='+', verbose_name='Bac reform AT',
    )
    kero_bac = models.ForeignKey(
        BacType, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='+', verbose_name='Bac kéro',
    )
    naphta_charge_bac = models.ForeignKey(
        BacType, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='+', verbose_name='Bac naphta charge',
    )
    go_bac = models.ForeignKey(
        BacType, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='+', verbose_name='Bac go',
    )
    go_lourd_bac = models.ForeignKey(
        BacType, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='+', verbose_name='Bac go lourd',
    )
    residu_bac = models.ForeignKey(
        BacType, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='+', verbose_name='Bac résidu',
    )
    slop_bac = models.ForeignKey(
        BacType, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='+', verbose_name='Bac slop',
    )
    go_de_tete_bac = models.ForeignKey(
        BacType, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='+', verbose_name='Bac go de tete',
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['date', 'hour']
        constraints = [
            models.UniqueConstraint(
                fields=['date', 'hour'],
                name='unique_mouvement_bacs_point_date_hour',
            )
        ]
        verbose_name = 'Point Mouvement des bacs'
        verbose_name_plural = 'Points Mouvement des bacs'

    def __str__(self):
        return f'{self.date} {self.get_hour_display()}'


class BacTagConfig(models.Model):
    """
    Association bac → tag IP21 pour un produit du tableau Mouvement des bacs.
    Un produit peut avoir N bacs, chacun avec son propre tag IP21.
    La valeur affichée dans le tableau = somme des valeurs de tous les tags du produit.
    """
    product_slug = models.CharField(
        max_length=50,
        choices=[(s, s) for s in PRODUCT_SLUGS],
        verbose_name='Produit',
    )
    bac_name = models.CharField(
        max_length=50,
        verbose_name='Nom du bac',
        help_text='Ex. D 501, T 521',
    )
    ip21_tag = models.CharField(
        max_length=200,
        blank=True,
        default='',
        verbose_name='Tag IP21',
    )
    order = models.PositiveSmallIntegerField(default=0, verbose_name='Ordre')

    class Meta:
        unique_together = ['product_slug', 'bac_name']
        ordering = ['product_slug', 'order', 'bac_name']
        verbose_name = 'Config Bac → Tag IP21'
        verbose_name_plural = 'Configs Bacs → Tags IP21'

    def __str__(self):
        return f'{self.product_slug} | {self.bac_name} → {self.ip21_tag or "—"}'
