from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.http import HttpResponseNotFound
from django.urls import re_path
from django.views.static import serve
import posixpath
from urllib.parse import unquote


def serve_public_media(request, path):
    normalized = posixpath.normpath(unquote(path).replace('\\', '/')).lstrip('/').casefold()
    if normalized == 'knowledge' or normalized.startswith('knowledge/'):
        return HttpResponseNotFound()
    return serve(request, path, document_root=settings.MEDIA_ROOT)

urlpatterns = [
    path('media/knowledge/', lambda request: HttpResponseNotFound()),
    path('media/knowledge/<path:unused>', lambda request, unused: HttpResponseNotFound()),
    path('admin/', admin.site.urls),
    path('api/', include('web.api_urls')),      # 认证 + 聊天 API
    path('', include('web.urls')),              # 前端页面（最后，别抢前面的）
]

# Development only. In production nginx serves these.
if settings.DEBUG:
    urlpatterns += [re_path(r'^media/(?P<path>.*)$', serve_public_media)]
