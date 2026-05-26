# Conversion CharField -> FloatField pour les colonnes c105, c261, c106

from django.db import migrations, models

COLUMN_KEYS = ['c105', 'c261', 'c106']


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
    GazPoint = apps.get_model('gaz', 'GazPoint')
    update_fields = [f'{k}_new' for k in COLUMN_KEYS]
    for row in GazPoint.objects.all():
        for key in COLUMN_KEYS:
            val = getattr(row, key, None)
            setattr(row, f'{key}_new', _convert_value_to_float(val))
        row.save(update_fields=update_fields)


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('gaz', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='gazpoint',
            name='c105_new',
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='gazpoint',
            name='c261_new',
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='gazpoint',
            name='c106_new',
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.RunPython(convert_char_to_float, noop_reverse),
        migrations.RemoveField(model_name='gazpoint', name='c105'),
        migrations.RenameField(model_name='gazpoint', old_name='c105_new', new_name='c105'),
        migrations.RemoveField(model_name='gazpoint', name='c261'),
        migrations.RenameField(model_name='gazpoint', old_name='c261_new', new_name='c261'),
        migrations.RemoveField(model_name='gazpoint', name='c106'),
        migrations.RenameField(model_name='gazpoint', old_name='c106_new', new_name='c106'),
    ]
