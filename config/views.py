import logging

from django.core.cache import cache
from django.db import connection
from django.http import JsonResponse

logger = logging.getLogger("django")


def health_check(request):
    """Перевірка для хостингу і моніторингу: чи працюють база і кеш."""
    checks = {}

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        checks["database"] = "ok"
    except Exception as error:
        logger.error("Health check: database error %s", error)
        checks["database"] = "error"

    try:
        cache.set("health_check", "ok", 10)
        checks["cache"] = "ok" if cache.get("health_check") == "ok" else "error"
    except Exception as error:
        logger.error("Health check: cache error %s", error)
        checks["cache"] = "error"

    is_ok = all(value == "ok" for value in checks.values())
    checks["status"] = "ok" if is_ok else "error"
    return JsonResponse(checks, status=200 if is_ok else 503)
