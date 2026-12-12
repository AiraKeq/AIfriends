from django.db import migrations
from django.db.models import Q

from web.models.character import DEFAULT_VOICE_ID


def remove_feiyu_voices(apps, schema_editor):
    Voice = apps.get_model('web', 'Voice')
    Character = apps.get_model('web', 'Character')

    feiyu_voices = Voice.objects.filter(
        Q(name__contains='肥鱼')
        | Q(voice_id__icontains='feiyu')
        | Q(voice_id__icontains='dafeiyu')
    )
    feiyu_ids = list(feiyu_voices.values_list('id', flat=True))
    if not feiyu_ids:
        return

    fallback_voice = (
        Voice.objects.filter(voice_id=DEFAULT_VOICE_ID)
        .exclude(id__in=feiyu_ids)
        .first()
    )
    Character.objects.filter(voice_id__in=feiyu_ids).update(
        voice_id=fallback_voice.id if fallback_voice else None
    )
    feiyu_voices.delete()


class Migration(migrations.Migration):

    dependencies = [
        ('web', '0032_character_persona_spec'),
    ]

    operations = [
        migrations.RunPython(remove_feiyu_voices, migrations.RunPython.noop),
    ]
