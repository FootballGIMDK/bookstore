from .base import *  # noqa: F401,F403
from .base import INSTALLED_APPS, MIDDLEWARE, TESTING

DEBUG = True

ALLOWED_HOSTS = ["localhost", "127.0.0.1", "0.0.0.0"]

# під час тестів тулбар не потрібен (так радить документація debug toolbar)
if not TESTING:
    INSTALLED_APPS += ["debug_toolbar"]
    MIDDLEWARE += ["debug_toolbar.middleware.DebugToolbarMiddleware"]

INTERNAL_IPS = ["127.0.0.1"]

# в докері запит приходить не з 127.0.0.1, тому показуємо тулбар завжди
DEBUG_TOOLBAR_CONFIG = {
    "SHOW_TOOLBAR_CALLBACK": lambda request: True,
}
