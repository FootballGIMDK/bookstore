import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

app = Celery("bookstore")
# всі налаштування з settings.py, які починаються з CELERY_
app.config_from_object("django.conf:settings", namespace="CELERY")
# шукає tasks.py у всіх apps
app.autodiscover_tasks()
