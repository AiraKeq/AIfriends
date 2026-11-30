from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


def seed_voices(apps, schema_editor):
    """预置 DeepSeek 的两个内置音色。

    换成阿里云之后再按它的音色表补，这里先只放能用的。
    """
    Voice = apps.get_model('web', 'Voice')
    if Voice.objects.exists():
        return
    Voice.objects.create(name='海星（女声）', voice_id='stella')
    Voice.objects.create(name='暗潮（男声）', voice_id='tide')


def unseed_voices(apps, schema_editor):
    Voice = apps.get_model('web', 'Voice')
    Voice.objects.filter(voice_id__in=['stella', 'tide']).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('web', '0008_systemprompt'),
    ]

    operations = [
        migrations.CreateModel(
            name='Voice',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100)),
                ('voice_id', models.CharField(max_length=100)),
                ('create_time', models.DateTimeField(default=django.utils.timezone.now)),
            ],
            options={
                'ordering': ['id'],
            },
        ),
        migrations.AddField(
            model_name='character',
            name='voice',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='characters',
                to='web.voice',
            ),
        ),
        migrations.RunPython(seed_voices, unseed_voices),
    ]
