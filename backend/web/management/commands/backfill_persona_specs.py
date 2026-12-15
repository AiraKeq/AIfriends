"""为已有角色批量生成并校准结构化 persona_spec。"""
from django.core.management.base import BaseCommand

from web.persona_generator import backfill_empty_persona_specs


class Command(BaseCommand):
    help = '基于 Humanizer-zh 去 AI 味规范，为缺少结构化人设的角色自动补全 persona_spec'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='重新生成并覆盖所有角色的 persona_spec（包括已填写的）',
        )

    def handle(self, *args, **options):
        updated = backfill_empty_persona_specs(force=bool(options.get('force')))
        if not updated:
            self.stdout.write(self.style.WARNING('未写入任何角色人设（可能已全部补全，或当前环境无法连接大模型接口）。'))
            return
        for row in updated:
            self.stdout.write(
                f"已补全角色 [{row['id']}] {row['name']}（风格：{row['style_mode']}，示范数：{row['examples_count']}）"
            )
        self.stdout.write(self.style.SUCCESS(f'共完成 {len(updated)} 个角色的结构化人设补全。'))
