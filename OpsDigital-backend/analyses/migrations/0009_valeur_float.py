# Conversion CharField -> FloatField pour les 18 mesures Analyses du laboratoire

from django.db import migrations, models

MEASURE_SLUGS = [
    'densite_15', 'tv', 'viscosite', 'flash', 'pi',
    'pct_5', 'pct_10', 'pct_20', 'pct_50', 'pct_90', 'pct_95',
    'pf', 'pct_dist', 'residu', 'congel', 'p_trouble', 'couleur', 'cetane',
]


def _convert_value_to_float(val):
    if val is None or (isinstance(val, str) and not val.strip()):
        return None
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip().replace(',', '.')
    try:
        return float(s)
    except (ValueError, TypeError):
        return None


def convert_char_to_float(apps, schema_editor):
    AnalyseLaboratoire = apps.get_model('analyses', 'AnalyseLaboratoire')
    update_fields = [f'{s}_new' for s in MEASURE_SLUGS]
    for row in AnalyseLaboratoire.objects.all():
        for slug in MEASURE_SLUGS:
            val = getattr(row, slug, None)
            setattr(row, f'{slug}_new', _convert_value_to_float(val))
        row.save(update_fields=update_fields)


def noop_reverse(apps, schema_editor):
    pass


def make_add_field(slug):
    return migrations.AddField(
        model_name='analyselaboratoire',
        name=f'{slug}_new',
        field=models.FloatField(blank=True, null=True),
    )


def make_remove_rename(slug):
    return [
        migrations.RemoveField(model_name='analyselaboratoire', name=slug),
        migrations.RenameField(model_name='analyselaboratoire', old_name=f'{slug}_new', new_name=slug),
    ]


operations = [make_add_field(s) for s in MEASURE_SLUGS]
operations.append(migrations.RunPython(convert_char_to_float, noop_reverse))
for s in MEASURE_SLUGS:
    operations.extend(make_remove_rename(s))


class Migration(migrations.Migration):

    dependencies = [
        ('analyses', '0008_add_date_creneau_index'),
    ]

    operations = operations
