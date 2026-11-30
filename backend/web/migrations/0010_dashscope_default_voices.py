from django.db import migrations

# 阿里云 CosyVoice v3-flash 的系统预置音色（官方音色列表里的常用中文款）。
# voice_id 不带 cosyvoice- 前缀，chat.py 会默认按 cosyvoice-v3-flash 合成。
DEFAULT_VOICE_ID = 'longanyang'

DEFAULT_VOICES = [
    ('龙安洋（男）', 'longanyang'),
    ('龙小淳（女）', 'longxiaochun_v3'),
    ('龙小夏（女）', 'longxiaoxia_v3'),
    ('龙华（女）', 'longhua_v3'),
    ('龙安欢（女）', 'longanhuan_v3'),
    ('龙安莉（女）', 'longanli_v3'),
    ('龙橙（男）', 'longcheng_v3'),
    ('龙安昀（男）', 'longanyun_v3'),
    ('龙老铁（男）', 'longlaotie_v3'),
    ('龙飞（男）', 'longfei_v3'),
]

LEGACY_DEEPSEEK_VOICES = ('stella', 'tide')


def seed_dashscope_voices(apps, schema_editor):
    """改用阿里云默认音色：预置常用系统音色，并把现有角色统一指到默认音色。"""
    Voice = apps.get_model('web', 'Voice')
    Character = apps.get_model('web', 'Character')

    for name, voice_id in DEFAULT_VOICES:
        Voice.objects.get_or_create(voice_id=voice_id, defaults={'name': name})

    default_voice = Voice.objects.filter(voice_id=DEFAULT_VOICE_ID).first()
    # 先迁移角色引用，再删旧音色，避免 SET_NULL 把角色音色清空
    Character.objects.update(voice=default_voice)
    Voice.objects.filter(voice_id__in=LEGACY_DEEPSEEK_VOICES).delete()


def unseed_dashscope_voices(apps, schema_editor):
    Voice = apps.get_model('web', 'Voice')
    Character = apps.get_model('web', 'Character')

    Voice.objects.get_or_create(voice_id='stella', defaults={'name': '海星（女声）'})
    Voice.objects.get_or_create(voice_id='tide', defaults={'name': '暗潮（男声）'})
    stella = Voice.objects.filter(voice_id='stella').first()
    Character.objects.update(voice=stella)
    Voice.objects.filter(voice_id__in=[v for _, v in DEFAULT_VOICES]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('web', '0009_voice'),
    ]

    operations = [
        migrations.RunPython(seed_dashscope_voices, unseed_dashscope_voices),
    ]
