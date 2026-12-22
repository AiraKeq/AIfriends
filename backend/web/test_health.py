"""健康检查与前端入口缓存头测试。"""
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.core.exceptions import ImproperlyConfigured
from django.test import TestCase, override_settings

from backend.settings import validate_production_security_config
from web.views import health as health_views


class HealthViewTests(TestCase):
    @override_settings(APP_VERSION='2026.12.15-test')
    def test_health_reports_public_status_only(self):
        response = self.client.get('/api/health/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'ok')
        self.assertNotIn('version', data)
        self.assertNotIn('db', data)
        self.assertIn('no-store', response['Cache-Control'])

    def test_health_degraded_when_db_unavailable(self):
        with patch.object(health_views.connection, 'cursor', side_effect=RuntimeError('db down')):
            response = self.client.get('/api/health/')
        self.assertEqual(response.status_code, 503)
        data = response.json()
        self.assertEqual(data['status'], 'degraded')
        self.assertNotIn('version', data)
        self.assertNotIn('db', data)

    def test_index_html_is_never_cached_and_does_not_leak_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            index_path = Path(tmp) / 'static' / 'frontend' / 'index.html'
            index_path.parent.mkdir(parents=True)
            index_path.write_text('<html><body>ok</body></html>', encoding='utf-8')
            with override_settings(BASE_DIR=tmp, APP_VERSION='2026.12.15-test'):
                response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn('no-cache', response['Cache-Control'])
        self.assertIn('no-store', response['Cache-Control'])
        self.assertNotIn('X-App-Version', response)


class SecurityDefaultsTests(TestCase):
    def test_production_config_fails_closed_on_weak_or_missing_settings(self):
        for bad_key in ('', 'short', 'django-insecure-test-key', 'replace-with-a-long-random-secret-key'):
            with self.subTest(bad_key=bad_key):
                with self.assertRaises(ImproperlyConfigured):
                    validate_production_security_config(False, bad_key, ['lorrie.ltd'])

        with self.assertRaises(ImproperlyConfigured):
            validate_production_security_config(False, 'a' * 40, [])

        validate_production_security_config(False, 'a' * 40, ['lorrie.ltd'])
        validate_production_security_config(True, '', [])

    def test_settings_default_debug_is_false_without_static_insecure_key(self):
        settings_path = Path(__file__).resolve().parents[1] / 'backend' / 'settings.py'
        text = settings_path.read_text(encoding='utf-8')
        self.assertIn("_env_bool('DJANGO_DEBUG', default=False)", text)
        self.assertNotIn("django-insecure-#%", text)
