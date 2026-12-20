import logging

from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

logger = logging.getLogger("users")


@receiver(user_logged_in)
def log_login(sender, request, user, **kwargs):
    logger.info("User logged in: %s", user.username)


@receiver(user_logged_out)
def log_logout(sender, request, user, **kwargs):
    if user:
        logger.info("User logged out: %s", user.username)


@receiver(user_login_failed)
def log_login_failed(sender, credentials, request, **kwargs):
    logger.warning("Login failed for: %s", credentials.get("username"))
