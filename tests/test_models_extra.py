"""Додаткові тести для моделей Book, Category і Order."""

from decimal import Decimal

import pytest
from django.db import IntegrityError
from django.db.models.deletion import ProtectedError

from catalog.models import Book, Category
from orders.models import Order, OrderItem

from .factories import BookFactory, CategoryFactory, OrderFactory, OrderItemFactory, UserFactory

pytestmark = pytest.mark.django_db


# ---------- Category ----------


def test_category_slug_is_unique():
    CategoryFactory(slug="kids")
    with pytest.raises(IntegrityError):
        Category.objects.create(name="Kids 2", slug="kids")


def test_categories_ordered_by_name():
    CategoryFactory(name="Poetry", slug="poetry")
    CategoryFactory(name="Art", slug="art")
    assert [c.name for c in Category.objects.all()] == ["Art", "Poetry"]


def test_category_books_related_name():
    category = CategoryFactory()
    BookFactory.create_batch(3, category=category)
    assert category.books.count() == 3


# ---------- Book ----------


def test_book_default_stock_is_zero():
    book = Book.objects.create(title="Empty", author="Nobody", price=Decimal("10.00"))
    assert book.stock == 0
    assert book.in_stock is False


def test_book_category_set_null_on_delete():
    category = CategoryFactory()
    book = BookFactory(category=category)
    category.delete()
    book.refresh_from_db()
    assert book.category is None


def test_books_ordered_by_title():
    BookFactory(title="Zorro")
    BookFactory(title="Abetka")
    assert list(Book.objects.values_list("title", flat=True)) == ["Abetka", "Zorro"]


def test_book_created_at_is_set():
    assert BookFactory().created_at is not None


# ---------- Order ----------


def test_order_default_status_is_new():
    order = OrderFactory()
    assert order.status == Order.Status.NEW
    assert str(order) == f"Order #{order.id}"


def test_shipped_order_counts_as_paid():
    assert OrderFactory(status=Order.Status.SHIPPED).is_paid is True
    assert OrderFactory(status=Order.Status.CANCELED).is_paid is False


def test_empty_order_total_is_zero():
    assert OrderFactory().get_total_price() == 0


def test_order_items_deleted_with_order():
    item = OrderItemFactory()
    item.order.delete()
    assert not OrderItem.objects.filter(pk=item.pk).exists()


def test_book_in_order_cannot_be_deleted():
    item = OrderItemFactory()
    with pytest.raises(ProtectedError):
        item.book.delete()


def test_order_user_set_null_when_user_deleted():
    user = UserFactory()
    order = OrderFactory(user=user)
    user.delete()
    order.refresh_from_db()
    assert order.user is None


def test_orders_newest_first():
    first = OrderFactory()
    second = OrderFactory()
    assert list(Order.objects.all()) == [second, first]


def test_order_item_str():
    item = OrderItemFactory(book=BookFactory(title="Kobzar"), quantity=2)
    assert str(item) == "Kobzar x 2"
