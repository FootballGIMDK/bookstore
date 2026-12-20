import logging
import time

logger = logging.getLogger("requests")


class RequestTimeMiddleware:
    """Рахує скільки часу обробляється запит і пише це в лог."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.time()
        response = self.get_response(request)
        duration = (time.time() - start) * 1000

        user = request.user.username if request.user.is_authenticated else "anonymous"
        logger.info(
            "%s %s %s %.1fms user=%s",
            request.method,
            request.path,
            response.status_code,
            duration,
            user,
        )
        response["X-Request-Time-ms"] = f"{duration:.1f}"
        return response
