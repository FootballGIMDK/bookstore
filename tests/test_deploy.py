import os
import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db

BASE_DIR = Path(__file__).resolve().parent.parent


def test_health_check_ok(client):
    response = client.get(reverse("health"))
    assert response.status_code == 200
    assert response.json() == {"database": "ok", "cache": "ok", "status": "ok"}


def test_health_check_cache_down(client):
    with mock.patch("config.views.cache.set", side_effect=ConnectionError("redis down")):
        response = client.get(reverse("health"))
    assert response.status_code == 503
    assert response.json()["cache"] == "error"


def test_health_check_database_down(client):
    with mock.patch("config.views.connection.cursor", side_effect=Exception("db down")):
        response = client.get(reverse("health"))
    assert response.status_code == 503
    assert response.json()["database"] == "error"


def run_with_production_settings(command, **env):
    """Запускає manage.py з production settings в окремому процесі."""
    environment = {
        **os.environ,
        "DJANGO_SETTINGS_MODULE": "config.settings.production",
        "ALLOWED_HOSTS": "bookstore.example.com",
        **env,
    }
    return subprocess.run(
        [sys.executable, "manage.py", *command],
        cwd=BASE_DIR,
        env=environment,
        capture_output=True,
        text=True,
    )


def test_production_settings_pass_deploy_check():
    result = run_with_production_settings(
        ["check", "--deploy", "--fail-level", "WARNING"],
        SECRET_KEY="a-very-long-and-random-secret-key-for-production-check-1234567890",
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_production_requires_secret_key():
    result = run_with_production_settings(["check"], SECRET_KEY="")
    assert result.returncode != 0
    assert "SECRET_KEY must be set" in result.stderr
