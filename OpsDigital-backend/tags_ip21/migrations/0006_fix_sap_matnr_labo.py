"""
Migration de données : renseigne les MATNR SAP PROD confirmés pour les 3 produits
qui étaient vides dans 0005 (essenceTotale, goDeTete, reformat).
"""
from django.db import migrations

FEUILLE_ID = 'analyses-laboratoire'

UPDATES = [
    {'field_key': 'essenceTotale', 'sap_matnr': '5003', 'sap_plant': 'RAFF'},
    {'field_key': 'goDeTete',      'sap_matnr': '1306', 'sap_plant': 'RAFF'},
    {'field_key': 'reformat',      'sap_matnr': '1205', 'sap_plant': 'RAFF'},
]


def apply(apps, schema_editor):
    Ip21TagConfig = apps.get_model('tags_ip21', 'Ip21TagConfig')
    for upd in UPDATES:
        Ip21TagConfig.objects.filter(
            feuille_id=FEUILLE_ID,
            field_key=upd['field_key'],
        ).update(sap_matnr=upd['sap_matnr'], sap_plant=upd['sap_plant'])


def revert(apps, schema_editor):
    Ip21TagConfig = apps.get_model('tags_ip21', 'Ip21TagConfig')
    for upd in UPDATES:
        Ip21TagConfig.objects.filter(
            feuille_id=FEUILLE_ID,
            field_key=upd['field_key'],
        ).update(sap_matnr='', sap_plant='')


class Migration(migrations.Migration):
    dependencies = [
        ('tags_ip21', '0005_seed_sap_labo'),
    ]
    operations = [
        migrations.RunPython(apply, reverse_code=revert),
    ]
