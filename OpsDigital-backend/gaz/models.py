from django.db import models

"""
Modèle pour le tableau « Gaz ».

Une entrée = une date et un créneau horaire (7h, 11h, 15h, 19h, 23h, 03h),
avec une valeur numérique pour chaque colonne : C 105 (LPG C 105), C 261 (LPG C 261), C 106 (C4 C 106).
"""

# Créneaux (alignés sur le frontend data/gaz.ts : GAZ_HOURS)
HOUR_7H = '7h'
HOUR_11H = '11h'
HOUR_15H = '15h'
HOUR_19H = '19h'
HOUR_23H = '23h'
HOUR_03H = '03h'

HOUR_CHOICES = [
    (HOUR_7H, '7h'),
    (HOUR_11H, '11h'),
    (HOUR_15H, '15h'),
    (HOUR_19H, '19h'),
    (HOUR_23H, '23h'),
    (HOUR_03H, '03h'),
]
HOUR_KEYS = [HOUR_7H, HOUR_11H, HOUR_15H, HOUR_19H, HOUR_23H, HOUR_03H]

# Clés des colonnes (frontend : c105, c261, c106)
COLUMN_KEYS = ['c105', 'c261', 'c106']


def _float_field():
    """Champ numérique pour les valeurs (graphiques). Null = non renseigné."""
    return models.FloatField(null=True, blank=True)


class GazPoint(models.Model):
    """
    Une entrée = une date + un créneau (7h, 11h, 15h, 19h, 23h, 03h),
    avec une valeur numérique par colonne (c105, c261, c106).
    """

    date = models.DateField(db_index=True)
    hour = models.CharField(
        max_length=4,
        choices=HOUR_CHOICES,
        default=HOUR_7H,
        verbose_name='Créneau horaire',
    )

    c105 = _float_field()
    c261 = _float_field()
    c106 = _float_field()

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['date', 'hour']
        constraints = [
            models.UniqueConstraint(
                fields=['date', 'hour'],
                name='unique_gaz_point_date_hour',
            )
        ]
        verbose_name = 'Point Gaz'
        verbose_name_plural = 'Points Gaz'

    def __str__(self) -> str:
        return f'{self.date} {self.get_hour_display()}'
