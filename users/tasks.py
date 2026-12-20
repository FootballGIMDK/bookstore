import logging

from celery import shared_task
from django.contrib.sessions.models import Session
from django.core.management import call_command
from django.utils import timezone

logger = logging.getLogger("users")


@shared_task
def clear_expired_sessions():
    """Видаляє прострочені сесії з бази (те саме що manage.py clearsessions)."""
    expired = Session.objects.filter(expire_date__lt=timezone.now()).count()
    call_command("clearsessions")
    logger.info("Expired sessions removed: %s", expired)
    return expired
