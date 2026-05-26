# Une entrée = (produit, date, créneau) avec 18 champs mesure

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


def gen_remove_252():
    for p in PRODUCT_FIELD_NAMES:
        for m in MEASURE_SLUGS:
            yield migrations.RemoveField(
                model_name='analyselaboratoire',
                name=f'{p}_{m}',
            )


class Migration(migrations.Migration):

    dependencies = [
        ('analyses', '0005_produit_par_mesure'),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name='analyselaboratoire',
            name='unique_analyse_labo_date_creneau',
        ),
        migrations.AddField(
            model_name='analyselaboratoire',
            name='product',
            field=models.CharField(
                choices=[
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
                ],
                default='essence_leger',
                max_length=30,
                verbose_name='Produit',
            ),
            preserve_default=False,
        ),
        migrations.AddField(model_name='analyselaboratoire', name='densite_15', field=_char()),
        migrations.AddField(model_name='analyselaboratoire', name='tv', field=_char()),
        migrations.AddField(model_name='analyselaboratoire', name='viscosite', field=_char()),
        migrations.AddField(model_name='analyselaboratoire', name='flash', field=_char()),
        migrations.AddField(model_name='analyselaboratoire', name='pi', field=_char()),
        migrations.AddField(model_name='analyselaboratoire', name='pct_5', field=_char()),
        migrations.AddField(model_name='analyselaboratoire', name='pct_10', field=_char()),
        migrations.AddField(model_name='analyselaboratoire', name='pct_20', field=_char()),
        migrations.AddField(model_name='analyselaboratoire', name='pct_50', field=_char()),
        migrations.AddField(model_name='analyselaboratoire', name='pct_90', field=_char()),
        migrations.AddField(model_name='analyselaboratoire', name='pct_95', field=_char()),
        migrations.AddField(model_name='analyselaboratoire', name='pf', field=_char()),
        migrations.AddField(model_name='analyselaboratoire', name='pct_dist', field=_char()),
        migrations.AddField(model_name='analyselaboratoire', name='residu', field=_char()),
        migrations.AddField(model_name='analyselaboratoire', name='congel', field=_char()),
        migrations.AddField(model_name='analyselaboratoire', name='p_trouble', field=_char()),
        migrations.AddField(model_name='analyselaboratoire', name='couleur', field=_char()),
        migrations.AddField(model_name='analyselaboratoire', name='cetane', field=_char()),
        migrations.AddConstraint(
            model_name='analyselaboratoire',
            constraint=models.UniqueConstraint(
                fields=('product', 'date', 'creneau'),
                name='unique_analyse_labo_product_date_creneau',
            ),
        ),
        *list(gen_remove_252()),
    ]
