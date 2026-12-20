from decimal import Decimal
from unittest import mock

import pytest
from django.contrib.sessions.middleware import SessionMiddleware
from django.core import mail
from django.test import RequestFactory

from cart.cart import Cart
from catalog.models import Book
from orders.forms import OrderCreateForm
from orders.models import Order
from orders.payments import create_checkout_session, is_session_paid
from orders.services import NotEnoughStock, create_order, send_order_created_email

from .factories import BookFactory, OrderFactory, OrderItemFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def cart():
    request = RequestFactory().get("/")
    SessionMiddleware(lambda r: None).process_request(request)
    return Cart(request)


def test_create_order_decreases_stock(cart, book, order_data, user):
    cart.add(book, quantity=2)
    form = OrderCreateForm(data=order_data)
    assert form.is_valid()

    order = create_order(form.cleaned_data, cart, user)

    assert order.user == user
    assert order.items.count() == 1
    assert Book.objects.get(pk=book.pk).stock == 3


def test_create_order_rollback_when_not_enough_stock(cart, book, order_data):
    other = BookFactory(stock=5)
    cart.add(book, quantity=2)
    cart.add(other, quantity=5)
    # поки книга лежала в кошику, її купили
    Book.objects.filter(pk=other.pk).update(stock=1)

    form = OrderCreateForm(data=order_data)
    form.is_valid()
    with pytest.raises(NotEnoughStock):
        create_order(form.cleaned_data, cart)

    assert Order.objects.count() == 0
    assert Book.objects.get(pk=book.pk).stock == 5


def test_send_order_email():
    order = OrderFactory(email="buyer@test.com")
    OrderItemFactory(order=order, book=BookFactory(title="Kobzar"), quantity=2)

    send_order_created_email(order)

    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == ["buyer@test.com"]
    assert "Kobzar x 2" in mail.outbox[0].body


def test_create_checkout_session_calls_stripe(settings):
    settings.STRIPE_SECRET_KEY = "sk_test_123"
    order = OrderFactory()
    OrderItemFactory(order=order, price=Decimal("199.99"), quantity=2)

    with mock.patch("stripe.checkout.Session.create") as stripe_create:
        stripe_create.return_value = mock.Mock(id="cs_1", url="https://stripe.test/cs_1")
        session = create_checkout_session(order, "http://site/ok/", "http://site/cancel/")

    assert session.id == "cs_1"
    kwargs = stripe_create.call_args.kwargs
    assert kwargs["line_items"][0]["price_data"]["unit_amount"] == 19999
    assert kwargs["line_items"][0]["quantity"] == 2
    assert kwargs["metadata"] == {"order_id": str(order.id)}
    assert kwargs["success_url"] == "http://site/ok/?session_id={CHECKOUT_SESSION_ID}"


@pytest.mark.parametrize("status, expected", [("paid", True), ("unpaid", False)])
def test_is_session_paid(status, expected):
    with mock.patch("stripe.checkout.Session.retrieve") as retrieve:
        retrieve.return_value = mock.Mock(payment_status=status)
        assert is_session_paid("cs_1") is expected
