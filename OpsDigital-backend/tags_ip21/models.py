from django.db import models


class Ip21TagConfig(models.Model):
    """
    Configuration d'un tag IP21 pour un champ d'une feuille de saisie.

    feuille_id  : identifiant frontend de la feuille (ex: 'production-valeur-electricite')
    field_key   : clé frontend du champ (ex: 'FO D349_30LJ002')
    source      : source de données pour ce champ ('manual', 'sap', 'ip21')
    ip21_tag    : identifiant du tag IP21 (ex: '30LI002'), vide si source != 'ip21'
    """

    SOURCE_MANUAL = 'manual'
    SOURCE_SAP = 'sap'
    SOURCE_IP21 = 'ip21'
    SOURCE_CHOICES = [
        (SOURCE_MANUAL, 'Manuel'),
        (SOURCE_SAP, 'SAP'),
        (SOURCE_IP21, 'IP21'),
    ]

    feuille_id = models.CharField(max_length=100, db_index=True)
    field_key = models.CharField(max_length=500)
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default=SOURCE_MANUAL)
    ip21_tag = models.CharField(max_length=200, blank=True, default='')
    sap_matnr = models.CharField(max_length=18, blank=True, default='')
    sap_plant = models.CharField(max_length=4, blank=True, default='')
    sap_lot = models.CharField(max_length=12, blank=True, default='')

    class Meta:
        unique_together = ['feuille_id', 'field_key']
        ordering = ['feuille_id', 'field_key']
        verbose_name = 'Config Tag IP21'
        verbose_name_plural = 'Configs Tags IP21'

    def __str__(self):
        return f'{self.feuille_id} | {self.field_key} → {self.source} ({self.ip21_tag or "—"})'
