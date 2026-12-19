"""账号登录时的遗留弱口令防线。

新注册/改密本来就经过 Django 密码校验；这里拦的是早期直接写库、绕过注册流程留下的
弱口令账号（例如用户名和密码都是 1），避免它们在部署后继续可登录。
"""

TRIVIAL_PASSWORD_VALUES = frozenset({
    '1', '123456', '1234567', '12345678', '123456789', '1234567890',
    '111111', '000000', 'password', 'password123', 'admin', 'admin123',
    'demo', 'demo123', 'qwerty', 'abc123', 'aifriends',
})


def is_trivial_weak_password(user, password: str) -> bool:
    """只识别明显不该继续放行的遗留弱口令，普通用户密码交给 Django 校验器。"""
    if not isinstance(password, str) or not password:
        return False
    normalized = password.strip().casefold()
    username = str(getattr(user, 'username', '') or '').strip().casefold()
    return (
        bool(username and normalized == username)
        or normalized in TRIVIAL_PASSWORD_VALUES
        or (normalized.isdigit() and len(normalized) <= 6)
    )


def blacklist_outstanding_refresh_tokens(user) -> None:
    """发现遗留弱口令时，顺手吊销该账号尚可用的 Refresh Token。"""
    if not user:
        return
    from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

    for token in OutstandingToken.objects.filter(user=user):
        BlacklistedToken.objects.get_or_create(token=token)
