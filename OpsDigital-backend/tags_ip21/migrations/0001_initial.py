from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name='Ip21TagConfig',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('feuille_id', models.CharField(db_index=True, max_length=100)),
                ('field_key', models.CharField(max_length=500)),
                ('source', models.CharField(
                    choices=[('manual', 'Manuel'), ('sap', 'SAP'), ('ip21', 'IP21')],
                    default='manual',
                    max_length=20,
                )),
                ('ip21_tag', models.CharField(blank=True, default='', max_length=200)),
            ],
            options={
                'verbose_name': 'Config Tag IP21',
                'verbose_name_plural': 'Configs Tags IP21',
                'ordering': ['feuille_id', 'field_key'],
            },
        ),
        migrations.AddConstraint(
            model_name='ip21tagconfig',
            constraint=models.UniqueConstraint(
                fields=['feuille_id', 'field_key'],
                name='unique_ip21_tag_config',
            ),
        ),
    ]
