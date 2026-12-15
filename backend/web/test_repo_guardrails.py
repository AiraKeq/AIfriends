"""仓库静态守门检查的证伪与行为测试：证明每项检查都能真实拦住过去犯过的错误。"""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import check_repo_guardrails as guardrails


class RepoGuardrailsTests(TestCase):
    def test_current_repo_passes_all_guardrails(self):
        self.assertEqual(guardrails.run_all_checks(), [])

    def test_bare_except_check_catches_past_mistake(self):
        with TemporaryDirectory() as tmp:
            sample = Path(tmp) / 'legacy_view.py'
            sample.write_text('try:\n    x = 1\nexcept:\n    x = 2\n', encoding='utf-8')
            errors = guardrails.find_bare_excepts(Path(tmp))
        self.assertEqual(len(errors), 1)
        self.assertIn('禁止裸 except:', errors[0])
        self.assertIn('ObjectDoesNotExist', errors[0])

    def test_ci_coverage_check_catches_missing_module(self):
        fake_ci = 'python manage.py test web.tests web.test_persona_prompt --noinput'
        errors = guardrails.check_ci_test_coverage(ci_text=fake_ci)
        self.assertTrue(any('web.test_voice_emotion' in err for err in errors), errors)

    def test_management_package_check_catches_missing_init(self):
        with TemporaryDirectory() as tmp:
            web_dir = Path(tmp) / 'web'
            cmds = web_dir / 'management' / 'commands'
            cmds.mkdir(parents=True)
            (cmds / 'sample.py').write_text('pass\n', encoding='utf-8')
            errors = guardrails.check_management_packages(web_dir)
        self.assertEqual(len(errors), 2)
        self.assertIn('__init__.py', errors[0])

    def test_persona_and_graph_checks_catch_regressions(self):
        bad_persona = "COMPANION_STYLE = '【说话风格】\\n30%概率只说一句话；经常只有几个字；草，这破网'"
        bad_graph = 'def inference_view(state): return refresh_system_memory_sections("sys", "", "")'
        errors = guardrails.check_persona_and_graph_invariants(
            persona_text=bad_persona,
            graph_text=bad_graph,
        )
        self.assertTrue(any('30%概率' in e for e in errors))
        self.assertTrue(any('经常只有几个字' in e for e in errors))
        self.assertTrue(any('独立脏字' in e for e in errors))
        self.assertTrue(any('build_layered_prompt' in e for e in errors))
