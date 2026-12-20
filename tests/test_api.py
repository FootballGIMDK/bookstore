"""Тести REST API (DRF APIClient)."""

from decimal import Decimal

import pytest
from django.core import mail
from django.core.cache import cache
from rest_framework.test import APIClient
from rest_framework.throttling import AnonRateThrottle

from cart.models import CartItem
from catalog.models import Book
from orders.models import Order

from .conftest import PASSWORD
from .factories import BookFactory, CategoryFactory, OrderFactory, OrderItemFactory, UserFactory

pytestmark = pytest.mark.django_db

BOOKS_URL = "/api/v1/books/"
CATEGORIES_URL = "/api/v1/categories/"
ORDERS_URL = "/api/v1/orders/"
CART_URL = "/api/v1/cart/"


@pytest.fixture(autouse=True)
def clear_cache():
    # лічильники throttling зберігаються в кеші
    cache.clear()


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture
def user_api(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


@pytest.fixture
def admin_api():
    client = APIClient()
    client.force_authenticate(UserFactory(is_staff=True))
    return client


@pytest.fixture
def order_payload():
    return {
        "first_name": "Ivan",
        "last_name": "Petrenko",
        "email": "ivan@test.com",
        "phone": "0501112233",
        "address": "Kyiv",
    }


# ---------- JWT ----------


def test_jwt_obtain_refresh_verify(api, user):
    response = api.post("/api/v1/token/", {"username": user.username, "password": PASSWORD})
    assert response.status_code == 200
    access, refresh = response.data["access"], response.data["refresh"]

    assert api.post("/api/v1/token/verify/", {"token": access}).status_code == 200
    response = api.post("/api/v1/token/refresh/", {"refresh": refresh})
    assert response.status_code == 200
    assert "access" in response.data


def test_jwt_wrong_password(api, user):
    response = api.post("/api/v1/token/", {"username": user.username, "password": "wrong"})
    assert response.status_code == 401


def test_jwt_token_gives_access(api, user):
    access = api.post(
        "/api/v1/token/", {"username": user.username, "password": PASSWORD}
    ).data["access"]
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    assert api.get(ORDERS_URL).status_code == 200


def test_invalid_token_rejected(api):
    api.credentials(HTTP_AUTHORIZATION="Bearer not-a-token")
    assert api.get(ORDERS_URL).status_code == 401


# ---------- Books ----------


def test_books_list_is_public(api, book):
    response = api.get(BOOKS_URL)
    assert response.status_code == 200
    assert response.data["count"] == 1
    # nested категорія
    assert response.data["results"][0]["category"]["slug"] == "programming"


def test_books_pagination_20_per_page(api):
    BookFactory.create_batch(25)
    response = api.get(BOOKS_URL)
    assert len(response.data["results"]) == 20
    assert response.data["next"] is not None


def test_books_filter(api, book):
    BookFactory(title="Cheap", price=Decimal("10"), category=CategoryFactory(slug="kids"))
    BookFactory(title="No stock", stock=0, category=book.category)

    assert api.get(BOOKS_URL, {"category": "kids"}).data["count"] == 1
    assert api.get(BOOKS_URL, {"max_price": "50"}).data["results"][0]["title"] == "Cheap"
    response = api.get(BOOKS_URL, {"in_stock": "false"})
    assert [b["title"] for b in response.data["results"]] == ["No stock"]


def test_books_search_and_ordering(api, book):
    BookFactory(title="Kobzar", author="Shevchenko", price=Decimal("50"))
    assert api.get(BOOKS_URL, {"search": "shevch"}).data["count"] == 1
    titles = [b["title"] for b in api.get(BOOKS_URL, {"ordering": "-price"}).data["results"]]
    assert titles == ["Fluent Python", "Kobzar"]


def test_book_detail(api, book):
    response = api.get(f"{BOOKS_URL}{book.pk}/")
    assert response.data["title"] == "Fluent Python"
    assert response.data["in_stock"] is True


def test_anonymous_cannot_create_book(api):
    response = api.post(BOOKS_URL, {"title": "X", "author": "Y", "price": "10"})
    assert response.status_code == 401


def test_user_cannot_create_book(user_api):
    response = user_api.post(BOOKS_URL, {"title": "X", "author": "Y", "price": "10"})
    assert response.status_code == 403


def test_admin_creates_updates_deletes_book(admin_api, category):
    response = admin_api.post(
        BOOKS_URL,
        {"title": "New", "author": "Me", "price": "99.90", "stock": 3, "category_id": category.pk},
    )
    assert response.status_code == 201
    book_id = response.data["id"]
    assert response.data["category"]["name"] == "Programming"

    response = admin_api.patch(f"{BOOKS_URL}{book_id}/", {"price": "120.00"})
    assert response.data["price"] == "120.00"

    assert admin_api.delete(f"{BOOKS_URL}{book_id}/").status_code == 204
    assert not Book.objects.filter(pk=book_id).exists()


def test_book_price_validation(admin_api):
    response = admin_api.post(BOOKS_URL, {"title": "X", "author": "Y", "price": "0"})
    assert response.status_code == 400
    assert "price" in response.data


# ---------- Categories ----------


def test_categories_list_with_books_count(api, book):
    response = api.get(CATEGORIES_URL)
    assert response.data["results"][0]["books_count"] == 1


def test_category_detail_has_nested_books(api, book):
    response = api.get(f"{CATEGORIES_URL}programming/")
    assert response.data["books"][0]["title"] == "Fluent Python"


def test_user_cannot_create_category(user_api):
    assert user_api.post(CATEGORIES_URL, {"name": "A", "slug": "a"}).status_code == 403


def test_admin_creates_category(admin_api):
    response = admin_api.post(CATEGORIES_URL, {"name": "Poetry", "slug": "poetry"})
    assert response.status_code == 201


# ---------- Cart ----------


def test_cart_requires_auth(api):
    assert api.get(CART_URL).status_code == 401


def test_cart_add_and_list(user_api, book):
    response = user_api.post(CART_URL, {"book_id": book.pk, "quantity": 2})
    assert response.status_code == 201
    response = user_api.get(CART_URL)
    assert response.data[0]["book"]["title"] == "Fluent Python"
    assert response.data[0]["cost"] == "2000.00"


def test_cart_add_same_book_increases_quantity(user_api, user, book):
    user_api.post(CART_URL, {"book_id": book.pk, "quantity": 1})
    response = user_api.post(CART_URL, {"book_id": book.pk, "quantity": 2})
    assert response.status_code == 200
    assert CartItem.objects.get(user=user).quantity == 3


def test_cart_quantity_more_than_stock(user_api, book):
    response = user_api.post(CART_URL, {"book_id": book.pk, "quantity": 100})
    assert response.status_code == 400


def test_cart_update_and_delete_item(user_api, book):
    item_id = user_api.post(CART_URL, {"book_id": book.pk, "quantity": 1}).data["id"]
    response = user_api.patch(f"{CART_URL}{item_id}/", {"quantity": 4})
    assert response.data["quantity"] == 4
    assert user_api.delete(f"{CART_URL}{item_id}/").status_code == 204


def test_cart_is_private(user_api, book):
    other_item = CartItem.objects.create(user=UserFactory(), book=book, quantity=1)
    assert user_api.get(CART_URL).data == []
    assert user_api.delete(f"{CART_URL}{other_item.pk}/").status_code == 404


def test_cart_clear(user_api, user, book):
    user_api.post(CART_URL, {"book_id": book.pk})
    assert user_api.delete(f"{CART_URL}clear/").status_code == 204
    assert not CartItem.objects.filter(user=user).exists()


# ---------- Checkout and orders ----------


def test_checkout_creates_order(user_api, user, book, order_payload):
    user_api.post(CART_URL, {"book_id": book.pk, "quantity": 2})
    response = user_api.post(f"{CART_URL}checkout/", order_payload)

    assert response.status_code == 201
    assert response.data["total_price"] == "2000.00"
    assert response.data["items"][0]["book"]["title"] == "Fluent Python"
    assert Book.objects.get(pk=book.pk).stock == 3
    assert not CartItem.objects.filter(user=user).exists()
    assert len(mail.outbox) == 1


def test_checkout_empty_cart(user_api, order_payload):
    response = user_api.post(f"{CART_URL}checkout/", order_payload)
    assert response.status_code == 400


def test_checkout_not_enough_stock(user_api, book, order_payload):
    user_api.post(CART_URL, {"book_id": book.pk, "quantity": 5})
    Book.objects.filter(pk=book.pk).update(stock=1)
    response = user_api.post(f"{CART_URL}checkout/", order_payload)
    assert response.status_code == 400
    assert Order.objects.count() == 0


def test_user_sees_only_own_orders(user_api, user):
    OrderFactory(user=user)
    OrderFactory(user=UserFactory())
    response = user_api.get(ORDERS_URL)
    assert response.data["count"] == 1


def test_admin_sees_all_orders(admin_api):
    OrderFactory.create_batch(3)
    assert admin_api.get(ORDERS_URL).data["count"] == 3


def test_owner_can_change_address_of_new_order(user_api, user):
    order = OrderFactory(user=user)
    response = user_api.patch(f"{ORDERS_URL}{order.pk}/", {"address": "Lviv"})
    assert response.status_code == 200
    assert response.data["address"] == "Lviv"


def test_owner_cannot_change_status(user_api, user):
    order = OrderFactory(user=user)
    user_api.patch(f"{ORDERS_URL}{order.pk}/", {"status": "shipped"})
    order.refresh_from_db()
    assert order.status == Order.Status.NEW


def test_owner_cannot_change_paid_order(user_api, user):
    order = OrderFactory(user=user, status=Order.Status.PAID)
    response = user_api.patch(f"{ORDERS_URL}{order.pk}/", {"address": "Lviv"})
    assert response.status_code == 400


def test_foreign_order_not_found(user_api):
    order = OrderFactory(user=UserFactory())
    assert user_api.get(f"{ORDERS_URL}{order.pk}/").status_code == 404


def test_admin_sets_status(admin_api):
    order = OrderFactory()
    OrderItemFactory(order=order)
    response = admin_api.post(f"{ORDERS_URL}{order.pk}/set_status/", {"status": "shipped"})
    assert response.status_code == 200
    assert response.data["status"] == "shipped"


def test_user_cannot_set_status(user_api, user):
    order = OrderFactory(user=user)
    response = user_api.post(f"{ORDERS_URL}{order.pk}/set_status/", {"status": "paid"})
    assert response.status_code == 403


def test_orders_filter_by_status(admin_api):
    OrderFactory(status=Order.Status.PAID)
    OrderFactory()
    assert admin_api.get(ORDERS_URL, {"status": "paid"}).data["count"] == 1


# ---------- Other ----------


def test_api_docs(api):
    assert api.get("/api/docs/").status_code == 200
    assert api.get("/api/schema/").status_code == 200


def test_cors_header(api, settings):
    response = api.get(BOOKS_URL, HTTP_ORIGIN="http://localhost:3000")
    assert response["Access-Control-Allow-Origin"] == "http://localhost:3000"


def test_cors_unknown_origin(api):
    response = api.get(BOOKS_URL, HTTP_ORIGIN="http://evil.com")
    assert "Access-Control-Allow-Origin" not in response


def test_throttling(api, monkeypatch):
    monkeypatch.setattr(AnonRateThrottle, "THROTTLE_RATES", {"anon": "3/minute", "user": None})
    statuses = [api.get(BOOKS_URL).status_code for _ in range(4)]
    assert statuses == [200, 200, 200, 429]
