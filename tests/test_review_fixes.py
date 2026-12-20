"""Тести на виправлення після code review."""

from unittest import mock

import pytest
from django.urls import reverse

from catalog.views import parse_price
from orders.models import Order

from .factories import BookFactory, OrderFactory

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "value, expected",
    [
        ("100", 100),
        ("10.5", 10.5),
        ("", None),
        (None, None),
        ("abc", None),
        ("-5", None),
        ("NaN", None),
        ("Infinity", None),
    ],
)
def test_parse_price(value, expected):
    assert parse_price(value) == expected


def test_book_list_with_bad_price_does_not_crash(client):
    BookFactory(title="Book")
    response = client.get(reverse("catalog:book_list"), {"min_price": "abc", "max_price": "x"})
    assert response.status_code == 200
    assert len(response.context["books"]) == 1


def test_order_created_even_if_email_fails(client, book, order_data):
    client.post(reverse("cart:add", args=[book.pk]), {"quantity": 1})
    with mock.patch("orders.views.send_order_email_task.delay", side_effect=OSError("redis down")):
        response = client.post(reverse("orders:create"), order_data)

    order = Order.objects.get()
    assert response.url == reverse("orders:created", args=[order.id])


def test_webhook_without_secret_is_rejected(client, settings):
    settings.STRIPE_WEBHOOK_SECRET = ""
    response = client.post(
        reverse("orders:stripe_webhook"), data="{}", content_type="application/json"
    )
    assert response.status_code == 400


def test_webhook_does_not_change_shipped_order(client, settings):
    settings.STRIPE_WEBHOOK_SECRET = "whsec_test"
    order = OrderFactory(status=Order.Status.SHIPPED)
    event = {
        "type": "checkout.session.completed",
        "data": {"object": {"metadata": {"order_id": str(order.id)}, "payment_status": "paid"}},
    }
    with mock.patch("stripe.Webhook.construct_event", return_value=event):
        client.post(reverse("orders:stripe_webhook"), data="{}", content_type="application/json")

    order.refresh_from_db()
    assert order.status == Order.Status.SHIPPED
