import pytest
from django.core.cache import cache
from django.test import Client

from .factories import BookFactory, CategoryFactory, ManagerFactory, UserFactory

PASSWORD = "Test-pass-123"


@pytest.fixture(autouse=True)
def clear_cache():
    # кеш (redis/locmem) не відкочується разом з БД, тому чистимо перед кожним тестом
    cache.clear()
    yield
    cache.clear()


@pytest.fixture(autouse=True)
def english_by_default(settings):
    # тексти в тестах перевіряємо англійською, переклад перевіряється окремо
    settings.LANGUAGE_CODE = "en"
    settings.STRIPE_SECRET_KEY = ""


@pytest.fixture
def client():
    return Client()


@pytest.fixture
def category():
    return CategoryFactory(name="Programming", slug="programming")


@pytest.fixture
def book(category):
    return BookFactory(title="Fluent Python", author="Luciano Ramalho", price="1000.00", stock=5,
                       category=category)


@pytest.fixture
def user():
    return UserFactory()


@pytest.fixture
def manager():
    return ManagerFactory()


@pytest.fixture
def user_client(user):
    client = Client()
    client.force_login(user)
    return client


@pytest.fixture
def manager_client(manager):
    client = Client()
    client.force_login(manager)
    return client


@pytest.fixture
def order_data():
    return {
        "first_name": "Ivan",
        "last_name": "Petrenko",
        "email": "ivan@test.com",
        "phone": "0501112233",
        "address": "Kyiv",
    }
