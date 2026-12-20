from decimal import Decimal

import pytest
from django.urls import reverse

from .factories import BookFactory, CategoryFactory

pytestmark = pytest.mark.django_db


def titles(response):
    return [book.title for book in response.context["books"]]


def test_book_list(client, book):
    response = client.get(reverse("catalog:book_list"))
    assert response.status_code == 200
    assert "Fluent Python" in titles(response)


def test_book_list_search(client, book):
    BookFactory(title="Kobzar", author="Shevchenko")
    response = client.get(reverse("catalog:book_list"), {"q": "shevch"})
    assert titles(response) == ["Kobzar"]


def test_book_list_filter_by_category(client, book):
    BookFactory(title="Other", category=CategoryFactory(slug="history"))
    response = client.get(reverse("catalog:book_list"), {"category": "programming"})
    assert titles(response) == ["Fluent Python"]


def test_book_list_filter_by_price_and_stock(client):
    BookFactory(title="Cheap", price=Decimal("50"), stock=1)
    BookFactory(title="Cheap no stock", price=Decimal("60"), stock=0)
    BookFactory(title="Expensive", price=Decimal("900"), stock=1)
    response = client.get(
        reverse("catalog:book_list"), {"max_price": "100", "in_stock": "1"}
    )
    assert titles(response) == ["Cheap"]


def test_book_list_sort_by_price(client):
    BookFactory(title="B", price=Decimal("300"))
    BookFactory(title="A", price=Decimal("100"))
    response = client.get(reverse("catalog:book_list"), {"sort": "-price"})
    assert titles(response) == ["B", "A"]


def test_book_list_pagination(client):
    BookFactory.create_batch(8)
    response = client.get(reverse("catalog:book_list"), {"page": 2})
    assert response.status_code == 200
    assert len(response.context["books"]) == 2


def test_book_detail(client, book):
    response = client.get(book.get_absolute_url())
    assert response.status_code == 200
    assert response.context["book"] == book


def test_book_detail_404(client):
    assert client.get(reverse("catalog:book_detail", args=[999])).status_code == 404


def test_create_book_needs_login(client):
    response = client.get(reverse("catalog:book_create"))
    assert response.status_code == 302
    assert "/users/login/" in response.url


def test_customer_cannot_create_book(user_client):
    assert user_client.get(reverse("catalog:book_create")).status_code == 403


def test_request_time_header(client):
    response = client.get(reverse("catalog:book_list"))
    assert "X-Request-Time-ms" in response


def test_async_stats(client, book):
    BookFactory(stock=0, category=book.category)
    response = client.get(reverse("catalog:stats"))
    assert response.status_code == 200
    assert response.context["books_count"] == 2
    assert response.context["in_stock_count"] == 1


def test_async_search_api(client, book):
    response = client.get(reverse("catalog:api_search"), {"q": "flu"})
    data = response.json()
    assert data["results"][0]["title"] == "Fluent Python"
    assert data["results"][0]["category"] == "Programming"


def test_async_search_api_short_query(client, book):
    response = client.get(reverse("catalog:api_search"), {"q": "f"})
    assert response.json() == {"results": []}


def test_async_availability(client, book):
    response = client.get(reverse("catalog:api_availability", args=[book.pk]))
    assert response.json() == {
        "id": book.pk,
        "title": "Fluent Python",
        "stock": 5,
        "in_stock": True,
    }


def test_async_availability_404(client):
    response = client.get(reverse("catalog:api_availability", args=[999]))
    assert response.status_code == 404
