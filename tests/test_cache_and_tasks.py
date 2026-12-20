import csv
from datetime import timedelta
from decimal import Decimal
from unittest import mock

import pytest
from celery.exceptions import Retry
from django.conf import settings as django_settings
from django.contrib.sessions.models import Session
from django.core import mail
from django.core.cache import cache
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from catalog.cache import book_cache_key, get_book_cached
from catalog.models import Book
from orders.models import Order
from orders.tasks import generate_sales_report, send_order_email_task
from users.tasks import clear_expired_sessions

from .factories import BookFactory, OrderFactory, OrderItemFactory

pytestmark = pytest.mark.django_db


# ---------- cache ----------


def test_book_detail_uses_low_level_cache(book):
    assert get_book_cached(book.pk) == book
    assert cache.get(book_cache_key(book.pk)) == book

    # update() не викликає сигнали, тому в кеші залишається стара назва
    Book.objects.filter(pk=book.pk).update(title="Changed")
    assert get_book_cached(book.pk).title == "Fluent Python"


def test_book_detail_page_cached(client, book):
    client.get(book.get_absolute_url())
    with CaptureQueriesContext(connection) as queries:
        response = client.get(book.get_absolute_url())

    book_queries = [q["sql"] for q in queries if "catalog_book" in q["sql"]]
    # залишився тільки запит "same category", сама книга взялась з кешу
    assert len(book_queries) == 1
    assert "NOT" in book_queries[0]
    assert response.context["book"].title == "Fluent Python"


def test_cache_cleared_when_book_saved(client, book):
    client.get(book.get_absolute_url())
    book.title = "Fluent Python 2"
    book.save()
    assert cache.get(book_cache_key(book.pk)) is None
    assert client.get(book.get_absolute_url()).context["book"].title == "Fluent Python 2"


def test_book_card_fragment_invalidated(client, book):
    assert "Fluent Python" in client.get(reverse("catalog:book_list")).content.decode()
    book.price = Decimal("777.00")
    book.save()
    assert "777.00" in client.get(reverse("catalog:book_list")).content.decode()


def test_book_card_invalidated_when_category_renamed(client, book, category):
    client.get(reverse("catalog:book_list"))
    category.name = "Python books"
    category.save()
    assert "Python books" in client.get(reverse("catalog:book_list")).content.decode()


def test_cache_cleared_when_book_deleted(book):
    get_book_cached(book.pk)
    pk = book.pk
    book.delete()
    assert get_book_cached(pk) is None


def test_search_api_view_cache(client, book):
    url = reverse("catalog:api_search")
    assert len(client.get(url, {"q": "python"}).json()["results"]) == 1
    BookFactory(title="Python Crash Course")
    # протягом хвилини віддається закешована відповідь
    assert len(client.get(url, {"q": "python"}).json()["results"]) == 1


# ---------- celery tasks ----------


def test_send_order_email_task():
    order = OrderFactory(email="buyer@test.com")
    OrderItemFactory(order=order)
    result = send_order_email_task.delay(order.id)
    assert result.get() == f"email sent for order {order.id}"
    assert mail.outbox[0].to == ["buyer@test.com"]


def test_send_order_email_task_unknown_order():
    assert send_order_email_task.delay(999).get() == "order not found"


def test_send_order_email_task_retries():
    order = OrderFactory()
    with mock.patch("orders.tasks.send_order_created_email", side_effect=OSError("smtp down")):
        with pytest.raises(Retry):
            send_order_email_task.delay(order.id)


def test_generate_sales_report(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    paid = OrderFactory(status=Order.Status.PAID)
    OrderItemFactory(order=paid, book=BookFactory(title="Kobzar"), price=Decimal("100"), quantity=3)
    not_paid = OrderFactory()
    OrderItemFactory(order=not_paid, book=BookFactory(title="Unpaid"), quantity=5)

    path = generate_sales_report.delay(days=1).get()

    with open(path, encoding="utf-8") as file:
        rows = list(csv.reader(file))
    assert rows[0] == ["book", "sold", "orders", "revenue"]
    assert rows[1][:3] == ["Kobzar", "3", "1"]
    assert len(rows) == 2
    assert "Revenue: 300" in mail.outbox[0].body


def test_clear_expired_sessions():
    Session.objects.create(
        session_key="old", session_data="", expire_date=timezone.now() - timedelta(days=1)
    )
    Session.objects.create(
        session_key="new", session_data="", expire_date=timezone.now() + timedelta(days=1)
    )
    assert clear_expired_sessions.delay().get() == 1
    assert list(Session.objects.values_list("session_key", flat=True)) == ["new"]


def test_celery_beat_schedule():
    tasks = {item["task"] for item in django_settings.CELERY_BEAT_SCHEDULE.values()}
    assert tasks == {"orders.tasks.generate_sales_report", "users.tasks.clear_expired_sessions"}
