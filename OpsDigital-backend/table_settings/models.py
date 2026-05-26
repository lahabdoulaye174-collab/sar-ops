from django.db import models


class TableSetting(models.Model):
    """
    Stocke un parametre de configuration d'un tableau (ex. ordre des colonnes).
    Une entree = (feuille_id, key) avec une valeur JSON.
    Exemple : feuille_id='reformateur-catalytique', key='column_order', value=[...]
    """
    feuille_id = models.CharField(max_length=100, db_index=True)
    key = models.CharField(max_length=100)
    value = models.JSONField()
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [('feuille_id', 'key')]
        verbose_name = 'Parametre tableau'
        verbose_name_plural = 'Parametres tableaux'

    def __str__(self):
        return f'{self.feuille_id} / {self.key}'
