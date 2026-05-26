# Generated manually - conversion CharField -> FloatField pour les valeurs produit

from django.db import migrations, models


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
    MouvementBacsPoint = apps.get_model('mouvement_des_bacs', 'MouvementBacsPoint')
    value_slugs = [
        'naphta_sesulf', 'kero_s_merox', 'brut_injection', 'brut', 'butane',
        'essence', 'naphta', 'reform_at', 'kero', 'naphta_charge',
        'go', 'go_lourd', 'residu', 'slop', 'go_de_tete',
    ]
    update_fields = [f'{s}_new' for s in value_slugs]
    for row in MouvementBacsPoint.objects.all():
        for slug in value_slugs:
            val = getattr(row, slug, None)
            setattr(row, f'{slug}_new', _convert_value_to_float(val))
        row.save(update_fields=update_fields)


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('mouvement_des_bacs', '0003_create_default_bac_types'),
    ]

    operations = [
        # Étape 1 : ajouter les nouveaux champs FloatField
        migrations.AddField(
            model_name='mouvementbacspoint',
            name='naphta_sesulf_new',
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='mouvementbacspoint',
            name='kero_s_merox_new',
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='mouvementbacspoint',
            name='brut_injection_new',
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='mouvementbacspoint',
            name='brut_new',
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='mouvementbacspoint',
            name='butane_new',
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='mouvementbacspoint',
            name='essence_new',
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='mouvementbacspoint',
            name='naphta_new',
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='mouvementbacspoint',
            name='reform_at_new',
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='mouvementbacspoint',
            name='kero_new',
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='mouvementbacspoint',
            name='naphta_charge_new',
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='mouvementbacspoint',
            name='go_new',
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='mouvementbacspoint',
            name='go_lourd_new',
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='mouvementbacspoint',
            name='residu_new',
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='mouvementbacspoint',
            name='slop_new',
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='mouvementbacspoint',
            name='go_de_tete_new',
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.RunPython(convert_char_to_float, noop_reverse),
        # Étape 3 : supprimer les anciens CharField et renommer _new vers le nom final
        migrations.RemoveField(model_name='mouvementbacspoint', name='naphta_sesulf'),
        migrations.RenameField(model_name='mouvementbacspoint', old_name='naphta_sesulf_new', new_name='naphta_sesulf'),
        migrations.RemoveField(model_name='mouvementbacspoint', name='kero_s_merox'),
        migrations.RenameField(model_name='mouvementbacspoint', old_name='kero_s_merox_new', new_name='kero_s_merox'),
        migrations.RemoveField(model_name='mouvementbacspoint', name='brut_injection'),
        migrations.RenameField(model_name='mouvementbacspoint', old_name='brut_injection_new', new_name='brut_injection'),
        migrations.RemoveField(model_name='mouvementbacspoint', name='brut'),
        migrations.RenameField(model_name='mouvementbacspoint', old_name='brut_new', new_name='brut'),
        migrations.RemoveField(model_name='mouvementbacspoint', name='butane'),
        migrations.RenameField(model_name='mouvementbacspoint', old_name='butane_new', new_name='butane'),
        migrations.RemoveField(model_name='mouvementbacspoint', name='essence'),
        migrations.RenameField(model_name='mouvementbacspoint', old_name='essence_new', new_name='essence'),
        migrations.RemoveField(model_name='mouvementbacspoint', name='naphta'),
        migrations.RenameField(model_name='mouvementbacspoint', old_name='naphta_new', new_name='naphta'),
        migrations.RemoveField(model_name='mouvementbacspoint', name='reform_at'),
        migrations.RenameField(model_name='mouvementbacspoint', old_name='reform_at_new', new_name='reform_at'),
        migrations.RemoveField(model_name='mouvementbacspoint', name='kero'),
        migrations.RenameField(model_name='mouvementbacspoint', old_name='kero_new', new_name='kero'),
        migrations.RemoveField(model_name='mouvementbacspoint', name='naphta_charge'),
        migrations.RenameField(model_name='mouvementbacspoint', old_name='naphta_charge_new', new_name='naphta_charge'),
        migrations.RemoveField(model_name='mouvementbacspoint', name='go'),
        migrations.RenameField(model_name='mouvementbacspoint', old_name='go_new', new_name='go'),
        migrations.RemoveField(model_name='mouvementbacspoint', name='go_lourd'),
        migrations.RenameField(model_name='mouvementbacspoint', old_name='go_lourd_new', new_name='go_lourd'),
        migrations.RemoveField(model_name='mouvementbacspoint', name='residu'),
        migrations.RenameField(model_name='mouvementbacspoint', old_name='residu_new', new_name='residu'),
        migrations.RemoveField(model_name='mouvementbacspoint', name='slop'),
        migrations.RenameField(model_name='mouvementbacspoint', old_name='slop_new', new_name='slop'),
        migrations.RemoveField(model_name='mouvementbacspoint', name='go_de_tete'),
        migrations.RenameField(model_name='mouvementbacspoint', old_name='go_de_tete_new', new_name='go_de_tete'),
    ]
