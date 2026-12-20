from decimal import Decimal

import pytest
from django.contrib.sessions.middleware import SessionMiddleware
from django.test import RequestFactory

from cart.cart import Cart

from .factories import BookFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def cart():
    request = RequestFactory().get("/")
    SessionMiddleware(lambda r: None).process_request(request)
    return Cart(request)


def test_add_book(cart, book):
    cart.add(book, quantity=2)
    assert len(cart) == 2


def test_add_same_book_twice_sums_quantity(cart, book):
    cart.add(book)
    cart.add(book, quantity=2)
    assert len(cart) == 3


def test_override_quantity(cart, book):
    cart.add(book, quantity=3)
    cart.add(book, quantity=1, override_quantity=True)
    assert len(cart) == 1


def test_quantity_not_more_than_stock(cart):
    book = BookFactory(stock=2)
    cart.add(book, quantity=10)
    assert len(cart) == 2


def test_zero_quantity_removes_book(cart, book):
    cart.add(book, quantity=2)
    cart.add(book, quantity=0, override_quantity=True)
    assert len(cart) == 0


def test_remove(cart, book):
    cart.add(book)
    cart.remove(book)
    assert len(cart) == 0


def test_clear(cart, book):
    cart.add(book)
    cart.add(BookFactory())
    cart.clear()
    assert len(cart) == 0


def test_total_price_and_iteration(cart):
    first = BookFactory(price=Decimal("100.00"))
    second = BookFactory(price=Decimal("25.50"))
    cart.add(first, quantity=2)
    cart.add(second, quantity=1)

    assert cart.get_total_price() == Decimal("225.50")
    items = {item["book"].pk: item for item in cart}
    assert items[first.pk]["total_price"] == Decimal("200.00")
