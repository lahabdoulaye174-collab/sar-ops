# Une entrée = (date, créneau) avec un champ par (produit, mesure)

from django.db import migrations, models

PRODUCT_FIELD_NAMES = [
    'essence_leger', 'essence_totale', 'naphta', 'kerosene', 'go_atm', 'go_sv',
    'go_total', 'go_de_tete', 'go_lourd', 'residu_sv', 'residu_atm', 'reformat', 'g201', 'g202',
]
MEASURE_SLUGS = [
    'densite_15', 'tv', 'viscosite', 'flash', 'pi',
    'pct_5', 'pct_10', 'pct_20', 'pct_50', 'pct_90', 'pct_95',
    'pf', 'pct_dist', 'residu', 'congel', 'p_trouble', 'couleur', 'cetane',
]


def _char():
    return models.CharField(blank=True, default='', max_length=50)


def gen_add_operations():
    for p in PRODUCT_FIELD_NAMES:
        for m in MEASURE_SLUGS:
            yield migrations.AddField(
                model_name='analyselaboratoire',
                name=f'{p}_{m}',
                field=_char(),
            )


class Migration(migrations.Migration):

    dependencies = [
        ('analyses', '0004_analyselaboratoire_creneau'),
    ]

    operations = [
        *list(gen_add_operations()),
        migrations.RemoveConstraint(
            model_name='analyselaboratoire',
            name='unique_analyse_labo_date_property_creneau',
        ),
        migrations.AddConstraint(
            model_name='analyselaboratoire',
            constraint=models.UniqueConstraint(
                fields=('date', 'creneau'),
                name='unique_analyse_labo_date_creneau',
            ),
        ),
        migrations.RemoveField(model_name='analyselaboratoire', name='property'),
        migrations.RemoveField(model_name='analyselaboratoire', name='essence_leger'),
        migrations.RemoveField(model_name='analyselaboratoire', name='essence_totale'),
        migrations.RemoveField(model_name='analyselaboratoire', name='naphta'),
        migrations.RemoveField(model_name='analyselaboratoire', name='kerosene'),
        migrations.RemoveField(model_name='analyselaboratoire', name='go_atm'),
        migrations.RemoveField(model_name='analyselaboratoire', name='go_sv'),
        migrations.RemoveField(model_name='analyselaboratoire', name='go_total'),
        migrations.RemoveField(model_name='analyselaboratoire', name='go_de_tete'),
        migrations.RemoveField(model_name='analyselaboratoire', name='go_lourd'),
        migrations.RemoveField(model_name='analyselaboratoire', name='residu_sv'),
        migrations.RemoveField(model_name='analyselaboratoire', name='residu_atm'),
        migrations.RemoveField(model_name='analyselaboratoire', name='reformat'),
        migrations.RemoveField(model_name='analyselaboratoire', name='g201'),
        migrations.RemoveField(model_name='analyselaboratoire', name='g202'),
    ]
