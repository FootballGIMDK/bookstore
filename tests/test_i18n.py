import pytest
from django.conf import settings as django_settings
from django.urls import reverse

pytestmark = pytest.mark.django_db


def test_ukrainian_by_default(client, settings):
    settings.LANGUAGE_CODE = "uk"
    response = client.get(reverse("cart:detail"))
    assert "Кошик порожній" in response.content.decode()


def test_english_from_cookie(client, settings):
    settings.LANGUAGE_CODE = "uk"
    client.cookies[django_settings.LANGUAGE_COOKIE_NAME] = "en"
    response = client.get(reverse("cart:detail"))
    assert "Cart is empty" in response.content.decode()


def test_set_language_view(client, settings):
    settings.LANGUAGE_CODE = "en"
    response = client.post(reverse("set_language"), {"language": "uk", "next": "/cart/"})
    assert response.status_code == 302
    assert response.cookies[django_settings.LANGUAGE_COOKIE_NAME].value == "uk"
    assert "Кошик порожній" in client.get("/cart/").content.decode()


def test_model_verbose_name_translated():
    from django.utils import translation

    from catalog.models import Book

    with translation.override("uk"):
        assert str(Book._meta.verbose_name_plural) == "книги"
