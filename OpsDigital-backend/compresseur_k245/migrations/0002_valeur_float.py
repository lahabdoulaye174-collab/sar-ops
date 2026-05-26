# Conversion CharField -> FloatField pour les indicateurs Compresseur K 245

from django.db import migrations, models

INDICATOR_SLUGS = [
    'huile_t_h_27_tt_146',
    'huile_p_h_27_pt_136_a_b',
    'huile_p_filtre_27_pdt_147',
    'eau_eau_24_ti_155',
    'eau_eau_27_pi_157',
    'hydrogene_p_asp_27_pt_100_a_b',
    'hydrogene_p_ref_27_pt_101_a_b',
    'hydrogene_t_de_ch_b_27_ti_104_a_b',
    'hydrogene_t_de_ch_b_27_ti_105_a_b',
    'hydrogene_pct_charge_comp',
    'azote_n_cadre',
    'azote_p_n_27_pi_122',
    'azote_p_cadre',
    'air_air_ins_27_pi_180',
    'air_palier_comp_27_ti_117',
    'air_palier_comp_27_ti_118',
    'air_t_palier_cne_27_ti_116',
    'air_t_palier_ce_27_ti_112',
    'consommation_consom_go_d202',
    'consommation_consom_go_d314b',
    'consommation_consom_fo_d349',
    'consommation_consom_fo_d362',
    'consommation_consom_eb_th',
    'cotes_cote_d_202',
    'cotes_cote_d350',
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
    CompresseurK245Point = apps.get_model('compresseur_k245', 'CompresseurK245Point')
    update_fields = [f'{s}_new' for s in INDICATOR_SLUGS]
    for row in CompresseurK245Point.objects.all():
        for slug in INDICATOR_SLUGS:
            val = getattr(row, slug, None)
            setattr(row, f'{slug}_new', _convert_value_to_float(val))
        row.save(update_fields=update_fields)


def noop_reverse(apps, schema_editor):
    pass


def make_add_field(slug):
    return migrations.AddField(
        model_name='compresseurk245point',
        name=f'{slug}_new',
        field=models.FloatField(blank=True, null=True),
    )


def make_remove_rename(slug):
    return [
        migrations.RemoveField(model_name='compresseurk245point', name=slug),
        migrations.RenameField(model_name='compresseurk245point', old_name=f'{slug}_new', new_name=slug),
    ]


operations = [make_add_field(s) for s in INDICATOR_SLUGS]
operations.append(migrations.RunPython(convert_char_to_float, noop_reverse))
for s in INDICATOR_SLUGS:
    operations.extend(make_remove_rename(s))


class Migration(migrations.Migration):

    dependencies = [
        ('compresseur_k245', '0001_initial'),
    ]

    operations = operations
