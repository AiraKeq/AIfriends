from django.db import migrations

# 肥鱼（FeiyuVoice-CosyVoice3）本地声音服务的两个声线。
# voice_id 不带 cosyvoice- 前缀，chat.py / service.py 会先按 feiyu_ 前缀路由到本地服务。
FEIYU_VOICES = [
    ('肥鱼 · 可爱', 'feiyu_cute'),
    ('肥鱼 · 温柔', 'feiyu_gentle'),
]


def seed_feiyu_voices(apps, schema_editor):
    Voice = apps.get_model('web', 'Voice')
    for name, voice_id in FEIYU_VOICES:
        Voice.objects.get_or_create(voice_id=voice_id, defaults={'name': name})


def unseed_feiyu_voices(apps, schema_editor):
    Voice = apps.get_model('web', 'Voice')
    Voice.objects.filter(voice_id__in=[voice_id for _, voice_id in FEIYU_VOICES]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('web', '0030_guest_demo_and_character_prompts'),
    ]

    operations = [
        migrations.RunPython(seed_feiyu_voices, unseed_feiyu_voices),
    ]
