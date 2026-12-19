"""发布健康检查：只暴露存活/降级状态，不向匿名调用者暴露版本或数据库细节。"""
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
        },
        status=200 if db_ok else 503,
        json_dumps_params={'ensure_ascii': False},
    )
