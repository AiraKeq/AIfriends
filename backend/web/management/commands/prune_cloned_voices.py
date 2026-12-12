"""清理不再需要的「声音复刻」音色，只保留指定的那一个。

系统预置音色（longanyang 这种）不动；只处理 voice_id 以 cosyvoice- 开头的复刻音色。
被删音色引用到的角色会改绑到保留的那个音色。

用法：
  python manage.py prune_cloned_voices --keep cosyvoice-v3.5-plus-xxx --dry-run
  python manage.py prune_cloned_voices --keep cosyvoice-v3.5-plus-xxx
"""
from django.core.management.base import BaseCommand, CommandError

from web.models.character import Character, Voice

CLONED_PREFIX = 'cosyvoice-'


class Command(BaseCommand):
    help = '删除多余的复刻音色（cosyvoice-*），只保留 --keep 指定的那个'

    def add_arguments(self, parser):
        parser.add_argument('--keep', required=True, help='要保留的 voice_id')
        parser.add_argument('--dry-run', action='store_true', help='只列出会删什么，不改库')

    def handle(self, *args, **options):
        keep = Voice.objects.filter(voice_id=options['keep']).first()
        if keep is None:
            raise CommandError(f'找不到要保留的音色: {options["keep"]}')

        targets = (
            Voice.objects.filter(voice_id__startswith=CLONED_PREFIX)
            .exclude(id=keep.id)
            .order_by('id')
        )
        if not targets.exists():
            self.stdout.write(self.style.SUCCESS('没有需要清理的复刻音色'))
            return

        for voice in targets:
            used = Character.objects.filter(voice=voice).count()
            self.stdout.write(f'  #{voice.id} {voice.name} ({voice.voice_id}) 引用角色={used} -> 改绑到 {keep.voice_id}')

        if options['dry_run']:
            self.stdout.write(self.style.WARNING(f'[dry-run] 共 {targets.count()} 个音色未删除'))
            return

        Character.objects.filter(voice__in=targets).update(voice=keep)
        deleted = targets.delete()[0]
        self.stdout.write(self.style.SUCCESS(
            f'已删除 {deleted} 条复刻音色，保留 {keep.name} ({keep.voice_id})；'
            f'剩余音色 {Voice.objects.count()} 个'
        ))
