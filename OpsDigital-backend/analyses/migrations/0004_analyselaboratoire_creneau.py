# Ajout du créneau (7h, 15h, 23h) pour distinguer l'heure de prélèvement

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('analyses', '0003_un_seul_champ_par_produit'),
    ]

    operations = [
        migrations.AddField(
            model_name='analyselaboratoire',
            name='creneau',
            field=models.CharField(
                choices=[('h7', '7h'), ('h15', '15h'), ('h23', '23h')],
                default='h7',
                help_text='Prélèvement de 7h, 15h ou 23h',
                max_length=5,
                verbose_name='Heure de prélèvement',
            ),
        ),
        migrations.RemoveConstraint(
            model_name='analyselaboratoire',
            name='unique_analyse_labo_date_property',
        ),
        migrations.AddConstraint(
            model_name='analyselaboratoire',
            constraint=models.UniqueConstraint(
                fields=('date', 'property', 'creneau'),
                name='unique_analyse_labo_date_property_creneau',
            ),
        ),
    ]
