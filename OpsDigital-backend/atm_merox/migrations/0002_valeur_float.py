# Conversion CharField -> FloatField pour les indicateurs Atm/merox & pré flash

from django.db import migrations, models

INDICATOR_SLUGS = [
    'charge_brut_pres_entree_unite',
    'charge_brut_17_ft_001_debit_charge',
    'i_train_brut_10_pc_022_pression_d120',
    'i_train_brut_10_ti_062_t_entree_d120',
    'd120_10_kdi_029_niv_eau_d120',
    'four_f171_17_tc_025_transfert_f_171',
    'four_f171_17_tt_631_t_fumee_f_171',
    'four_f141_10_ti_055_t_fumee_hautrad_f_141',
    'four_f141_10_ti_040_t_transf_f_141',
    'four_f_101_10_ti_086_t_entree_brut_f_101',
    'four_f_101_10_ti_001_t_transf_f101',
    'four_f_101_10_fi_002_fumee_rad_f101',
    'four_f_101_10_fi_027_a_passe_a',
    'four_f_101_10_fi_027_b_passe_b',
    'four_f_101_10_fi_027_c_passe_c',
    'four_f_101_10_fi_027_d_passe_d',
    'c101_10_pi_001_press_tete_c101',
    'c101_10_fi_002_temp_tete_c101',
    'c101_amime_neut_c101',
    'c101_amime_film_c101',
    'c101_ph_eau_d_102',
    'c105_10_pi_002_press_c105',
    'c105_amime_film_c105',
    'c_106_10_pi_053_press_c106',
    'c114_ph_eau_d_141',
    'c141_10_pi_008_vide_z_flash',
    'c141_amime_neut_c141',
    'c141_amime_film_c141',
    'c171_amime_film_c171',
    'c171_amime_neut_c171',
    'c171_17_pc_022_press_tete_c171',
    'c171_17_tc_017_temp_tete_c171',
    'c171_ph_eau_d_171',
    'merox_80_pi_006_press_sortie_merox',
    'merox_pct_pompe_sode_3_b',
    'merox_80_fi_002_debit_chrge_merox',
    'dope_injection_dope_go',
    'dope_injection_dope_fo',
    'empty_category_debit_h20_g122',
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
    AtmMeroxPoint = apps.get_model('atm_merox', 'AtmMeroxPoint')
    update_fields = [f'{s}_new' for s in INDICATOR_SLUGS]
    for row in AtmMeroxPoint.objects.all():
        for slug in INDICATOR_SLUGS:
            val = getattr(row, slug, None)
            setattr(row, f'{slug}_new', _convert_value_to_float(val))
        row.save(update_fields=update_fields)


def noop_reverse(apps, schema_editor):
    pass


def make_add_field(slug):
    return migrations.AddField(
        model_name='atmmeroxpoint',
        name=f'{slug}_new',
        field=models.FloatField(blank=True, null=True),
    )


def make_remove_rename(slug):
    return [
        migrations.RemoveField(model_name='atmmeroxpoint', name=slug),
        migrations.RenameField(model_name='atmmeroxpoint', old_name=f'{slug}_new', new_name=slug),
    ]


operations = [make_add_field(s) for s in INDICATOR_SLUGS]
operations.append(migrations.RunPython(convert_char_to_float, noop_reverse))
for s in INDICATOR_SLUGS:
    operations.extend(make_remove_rename(s))


class Migration(migrations.Migration):

    dependencies = [
        ('atm_merox', '0001_initial'),
    ]

    operations = operations
