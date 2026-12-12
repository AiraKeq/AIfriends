from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('web', '0031_feiyu_voices'),
    ]

    operations = [
        migrations.AddField(
            model_name='character',
            name='persona_spec',
            field=models.JSONField(blank=True, default=dict),
        ),
    ]
