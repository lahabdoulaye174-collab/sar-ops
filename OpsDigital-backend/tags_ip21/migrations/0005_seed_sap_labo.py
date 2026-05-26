"""
Migration de données : initialise les configs SAP pour le tableau Analyses Laboratoire.
Chaque produit du tableau est associé à son MATNR SAP connu.
"""
from django.db import migrations

FEUILLE_ID = 'analyses-laboratoire'

# Produits avec MATNR confirmés via OData
SAP_CONFIGS = [
    {'field_key': 'essenceLeger',  'sap_matnr': '1200', 'sap_plant': 'RAFF'},
    {'field_key': 'essenceTotale', 'sap_matnr': '',     'sap_plant': ''},     # MATNR inconnu
    {'field_key': 'naphta',        'sap_matnr': '1203', 'sap_plant': 'RAFF'},
    {'field_key': 'kerosene',      'sap_matnr': '1304', 'sap_plant': 'RAFF'},
    {'field_key': 'goAtm',         'sap_matnr': '5014', 'sap_plant': 'RAFF'},
    {'field_key': 'goSv',          'sap_matnr': '5015', 'sap_plant': 'RAFF'},
    {'field_key': 'goTotal',       'sap_matnr': '5016', 'sap_plant': 'RAFF'},
    {'field_key': 'goDeTete',      'sap_matnr': '',     'sap_plant': ''},     # A confirmer (1303 ?)
    {'field_key': 'goLourd',       'sap_matnr': '1305', 'sap_plant': 'RAFF'},
    {'field_key': 'residuSv',      'sap_matnr': '5005', 'sap_plant': 'RAFF'},
    {'field_key': 'residuAtm',     'sap_matnr': '1401', 'sap_plant': ''},     # Plant TRAN ou RAFF à confirmer
    {'field_key': 'reformat',      'sap_matnr': '',     'sap_plant': ''},     # MATNR inconnu
    {'field_key': 'g201',          'sap_matnr': '1203', 'sap_plant': 'RAFF', 'sap_lot': ''},  # Lot à identifier en prod
    {'field_key': 'g202',          'sap_matnr': '1203', 'sap_plant': 'RAFF', 'sap_lot': ''},  # Lot à identifier en prod
]


def seed_sap_labo(apps, schema_editor):
    Ip21TagConfig = apps.get_model('tags_ip21', 'Ip21TagConfig')
    for cfg in SAP_CONFIGS:
        Ip21TagConfig.objects.update_or_create(
            feuille_id=FEUILLE_ID,
            field_key=cfg['field_key'],
            defaults={
                'source':    'sap',
                'sap_matnr': cfg.get('sap_matnr', ''),
                'sap_plant': cfg.get('sap_plant', ''),
                'sap_lot':   cfg.get('sap_lot', ''),
            },
        )


def unseed_sap_labo(apps, schema_editor):
    Ip21TagConfig = apps.get_model('tags_ip21', 'Ip21TagConfig')
    Ip21TagConfig.objects.filter(feuille_id=FEUILLE_ID).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('tags_ip21', '0004_add_sap_fields'),
    ]
    operations = [
        migrations.RunPython(seed_sap_labo, reverse_code=unseed_sap_labo),
    ]
