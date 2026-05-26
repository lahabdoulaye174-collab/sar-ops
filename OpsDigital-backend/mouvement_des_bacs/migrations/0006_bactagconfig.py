from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('mouvement_des_bacs', '0005_alter_bactype_order'),
    ]

    operations = [
        migrations.CreateModel(
            name='BacTagConfig',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('product_slug', models.CharField(
                    choices=[
                        ('naphta_sesulf', 'naphta_sesulf'), ('kero_s_merox', 'kero_s_merox'),
                        ('brut_injection', 'brut_injection'), ('brut', 'brut'),
                        ('butane', 'butane'), ('essence', 'essence'), ('naphta', 'naphta'),
                        ('reform_at', 'reform_at'), ('kero', 'kero'), ('naphta_charge', 'naphta_charge'),
                        ('go', 'go'), ('go_lourd', 'go_lourd'), ('residu', 'residu'),
                        ('slop', 'slop'), ('go_de_tete', 'go_de_tete'),
                    ],
                    max_length=50,
                    verbose_name='Produit',
                )),
                ('bac_name', models.CharField(help_text='Ex. D 501, T 521', max_length=50, verbose_name='Nom du bac')),
                ('ip21_tag', models.CharField(blank=True, default='', max_length=200, verbose_name='Tag IP21')),
                ('order', models.PositiveSmallIntegerField(default=0, verbose_name='Ordre')),
            ],
            options={
                'verbose_name': 'Config Bac → Tag IP21',
                'verbose_name_plural': 'Configs Bacs → Tags IP21',
                'ordering': ['product_slug', 'order', 'bac_name'],
                'unique_together': {('product_slug', 'bac_name')},
            },
        ),
    ]
