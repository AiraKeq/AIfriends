"""发布健康检查：不鉴权、不缓存，供部署脚本和外部探针确认版本与数据库可达。"""
from django.conf import settings
from django.db import connection
from django.http import JsonResponse
from django.views.decorators.cache import never_cache


@never_cache
def health(request):
    db_ok = True
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
    except Exception:
        db_ok = False

    return JsonResponse(
        {
            'status': 'ok' if db_ok else 'degraded',
            'version': settings.APP_VERSION,
            'db': db_ok,
        },
        status=200 if db_ok else 503,
        json_dumps_params={'ensure_ascii': False},
    )
