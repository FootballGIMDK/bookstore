from decimal import Decimal

import pytest

from orders.models import Order

from .factories import BookFactory, ManagerFactory, OrderFactory, OrderItemFactory, UserFactory

pytestmark = pytest.mark.django_db


def test_book_str(book):
    assert str(book) == "Fluent Python (Luciano Ramalho)"


def test_book_in_stock():
    assert BookFactory(stock=3).in_stock is True
    assert BookFactory(stock=0).in_stock is False


def test_book_absolute_url(book):
    assert book.get_absolute_url() == f"/books/{book.pk}/"


def test_category_str(category):
    assert str(category) == "Programming"


def test_order_total_price():
    order = OrderFactory()
    OrderItemFactory(order=order, price=Decimal("100.00"), quantity=2)
    OrderItemFactory(order=order, price=Decimal("50.50"), quantity=1)
    assert order.get_total_price() == Decimal("250.50")


def test_order_is_paid():
    order = OrderFactory()
    assert order.is_paid is False
    order.status = Order.Status.PAID
    assert order.is_paid is True


def test_order_item_cost():
    item = OrderItemFactory(price=Decimal("120.00"), quantity=3)
    assert item.get_cost() == Decimal("360.00")


def test_user_is_manager():
    assert ManagerFactory().is_manager is True
    assert UserFactory().is_manager is False
    assert UserFactory(is_superuser=True).is_manager is True
