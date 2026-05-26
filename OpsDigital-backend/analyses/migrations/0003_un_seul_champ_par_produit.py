# Un seul champ par produit (la valeur est la même pour 7h/15h/23h)

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('analyses', '0002_analyse_laboratoire_champs_explicites'),
    ]

    operations = [
        migrations.RemoveField(model_name='analyselaboratoire', name='essence_leger_h7'),
        migrations.RemoveField(model_name='analyselaboratoire', name='essence_leger_h15'),
        migrations.RemoveField(model_name='analyselaboratoire', name='essence_leger_h23'),
        migrations.RemoveField(model_name='analyselaboratoire', name='essence_totale_h7'),
        migrations.RemoveField(model_name='analyselaboratoire', name='essence_totale_h15'),
        migrations.RemoveField(model_name='analyselaboratoire', name='essence_totale_h23'),
        migrations.RemoveField(model_name='analyselaboratoire', name='naphta_h7'),
        migrations.RemoveField(model_name='analyselaboratoire', name='naphta_h15'),
        migrations.RemoveField(model_name='analyselaboratoire', name='naphta_h23'),
        migrations.RemoveField(model_name='analyselaboratoire', name='kerosene_h7'),
        migrations.RemoveField(model_name='analyselaboratoire', name='kerosene_h15'),
        migrations.RemoveField(model_name='analyselaboratoire', name='kerosene_h23'),
        migrations.RemoveField(model_name='analyselaboratoire', name='go_atm_h7'),
        migrations.RemoveField(model_name='analyselaboratoire', name='go_atm_h15'),
        migrations.RemoveField(model_name='analyselaboratoire', name='go_atm_h23'),
        migrations.RemoveField(model_name='analyselaboratoire', name='go_sv_h7'),
        migrations.RemoveField(model_name='analyselaboratoire', name='go_sv_h15'),
        migrations.RemoveField(model_name='analyselaboratoire', name='go_sv_h23'),
        migrations.RemoveField(model_name='analyselaboratoire', name='go_total_h7'),
        migrations.RemoveField(model_name='analyselaboratoire', name='go_total_h15'),
        migrations.RemoveField(model_name='analyselaboratoire', name='go_total_h23'),
        migrations.RemoveField(model_name='analyselaboratoire', name='go_de_tete_h7'),
        migrations.RemoveField(model_name='analyselaboratoire', name='go_de_tete_h15'),
        migrations.RemoveField(model_name='analyselaboratoire', name='go_de_tete_h23'),
        migrations.RemoveField(model_name='analyselaboratoire', name='go_lourd_h7'),
        migrations.RemoveField(model_name='analyselaboratoire', name='go_lourd_h15'),
        migrations.RemoveField(model_name='analyselaboratoire', name='go_lourd_h23'),
        migrations.RemoveField(model_name='analyselaboratoire', name='residu_sv_h7'),
        migrations.RemoveField(model_name='analyselaboratoire', name='residu_sv_h15'),
        migrations.RemoveField(model_name='analyselaboratoire', name='residu_sv_h23'),
        migrations.RemoveField(model_name='analyselaboratoire', name='residu_atm_h7'),
        migrations.RemoveField(model_name='analyselaboratoire', name='residu_atm_h15'),
        migrations.RemoveField(model_name='analyselaboratoire', name='residu_atm_h23'),
        migrations.RemoveField(model_name='analyselaboratoire', name='reformat_h7'),
        migrations.RemoveField(model_name='analyselaboratoire', name='reformat_h15'),
        migrations.RemoveField(model_name='analyselaboratoire', name='reformat_h23'),
        migrations.RemoveField(model_name='analyselaboratoire', name='g201_h7'),
        migrations.RemoveField(model_name='analyselaboratoire', name='g201_h15'),
        migrations.RemoveField(model_name='analyselaboratoire', name='g201_h23'),
        migrations.RemoveField(model_name='analyselaboratoire', name='g202_h7'),
        migrations.RemoveField(model_name='analyselaboratoire', name='g202_h15'),
        migrations.RemoveField(model_name='analyselaboratoire', name='g202_h23'),
        migrations.AddField(
            model_name='analyselaboratoire',
            name='essence_leger',
            field=models.CharField(blank=True, default='', max_length=50),
        ),
        migrations.AddField(
            model_name='analyselaboratoire',
            name='essence_totale',
            field=models.CharField(blank=True, default='', max_length=50),
        ),
        migrations.AddField(
            model_name='analyselaboratoire',
            name='naphta',
            field=models.CharField(blank=True, default='', max_length=50),
        ),
        migrations.AddField(
            model_name='analyselaboratoire',
            name='kerosene',
            field=models.CharField(blank=True, default='', max_length=50),
        ),
        migrations.AddField(
            model_name='analyselaboratoire',
            name='go_atm',
            field=models.CharField(blank=True, default='', max_length=50),
        ),
        migrations.AddField(
            model_name='analyselaboratoire',
            name='go_sv',
            field=models.CharField(blank=True, default='', max_length=50),
        ),
        migrations.AddField(
            model_name='analyselaboratoire',
            name='go_total',
            field=models.CharField(blank=True, default='', max_length=50),
        ),
        migrations.AddField(
            model_name='analyselaboratoire',
            name='go_de_tete',
            field=models.CharField(blank=True, default='', max_length=50),
        ),
        migrations.AddField(
            model_name='analyselaboratoire',
            name='go_lourd',
            field=models.CharField(blank=True, default='', max_length=50),
        ),
        migrations.AddField(
            model_name='analyselaboratoire',
            name='residu_sv',
            field=models.CharField(blank=True, default='', max_length=50),
        ),
        migrations.AddField(
            model_name='analyselaboratoire',
            name='residu_atm',
            field=models.CharField(blank=True, default='', max_length=50),
        ),
        migrations.AddField(
            model_name='analyselaboratoire',
            name='reformat',
            field=models.CharField(blank=True, default='', max_length=50),
        ),
        migrations.AddField(
            model_name='analyselaboratoire',
            name='g201',
            field=models.CharField(blank=True, default='', max_length=50),
        ),
        migrations.AddField(
            model_name='analyselaboratoire',
            name='g202',
            field=models.CharField(blank=True, default='', max_length=50),
        ),
    ]
