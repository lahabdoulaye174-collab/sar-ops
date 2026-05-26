# Conversion CharField -> FloatField pour les indicateurs Compresseur K 244

from django.db import migrations, models

INDICATOR_SLUGS = [
    'huile_pression_hrefp',
    'huile_pi_104_h_ph_graissage',
    'huile_press_diff_filtres_pdi_101',
    'huile_t_h_ref_pompe',
    'eau_t_sortie_certp',
    'eau_t_eau_refrig_sud',
    'eau_t_eau_refrig_nord',
    'hydrogene_pi_101_press_asp_gaz',
    'hydrogene_pi_102_press_asp_gaz',
    'hydrogene_t_102_ref_ligne_nord',
    'hydrogene_t_103_ref_ligne_sud',
    'hydrogene_t_101_t_aspirat',
    'hydrogene_t_104_temp_palier_carter',
    'hydrogene_temp_palier_volant_ti_105',
    'hydrogene_pct_charge_compress',
    'azote_pr_n2_av_detendeur',
    'azote_pr_n2_ap_detendeur',
    'azote_debit_n2_rotametre',
    'azote_pression_cadre_n2',
    'air_pr_air_demarrage',
    'air_pr_clapets',
    'moteur_k244_vitesse',
    'moteur_k244_pr_h_m',
    'moteur_k244_t_h_m',
    'moteur_k244_t_eau_mot',
    'moteur_k244_pr_air_turb_gauche',
    'moteur_k244_pr_air_turb_droite',
    'moteur_k244_t_fumees_vent_turb_echap_apres_turbo',
    'moteur_k244_t_echap_gauche',
    'moteur_k244_t_echap_droite',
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
    CompresseurK244Point = apps.get_model('compresseur_k244', 'CompresseurK244Point')
    update_fields = [f'{s}_new' for s in INDICATOR_SLUGS]
    for row in CompresseurK244Point.objects.all():
        for slug in INDICATOR_SLUGS:
            val = getattr(row, slug, None)
            setattr(row, f'{slug}_new', _convert_value_to_float(val))
        row.save(update_fields=update_fields)


def noop_reverse(apps, schema_editor):
    pass


def make_add_field(slug):
    return migrations.AddField(
        model_name='compresseurk244point',
        name=f'{slug}_new',
        field=models.FloatField(blank=True, null=True),
    )


def make_remove_rename(slug):
    return [
        migrations.RemoveField(model_name='compresseurk244point', name=slug),
        migrations.RenameField(model_name='compresseurk244point', old_name=f'{slug}_new', new_name=slug),
    ]


operations = [make_add_field(s) for s in INDICATOR_SLUGS]
operations.append(migrations.RunPython(convert_char_to_float, noop_reverse))
for s in INDICATOR_SLUGS:
    operations.extend(make_remove_rename(s))


class Migration(migrations.Migration):

    dependencies = [
        ('compresseur_k244', '0001_initial'),
    ]

    operations = operations
