"""Integration тести: повні сценарії користувача з кількома запитами."""

from unittest import mock

import pytest
import stripe
from django.contrib.auth.models import Group
from django.core import mail
from django.urls import reverse

from catalog.models import Book
from orders.models import Order
from users.models import User

from .conftest import PASSWORD
from .factories import BookFactory, OrderFactory, OrderItemFactory, UserFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def add_to_cart(client, book, quantity=1):
    return client.post(reverse("cart:add", args=[book.pk]), {"quantity": quantity})


def test_register_and_become_customer(client):
    response = client.post(
        reverse("users:register"),
        {
            "username": "olena",
            "email": "olena@test.com",
            "phone": "0670000000",
            "password1": "Strong-pass-123",
            "password2": "Strong-pass-123",
        },
    )
    assert response.status_code == 302

    user = User.objects.get(username="olena")
    assert user.groups.filter(name="Customers").exists()
    # після реєстрації користувач одразу залогінений
    assert client.get(reverse("users:profile")).status_code == 200


def test_login_and_logout(client, user):
    response = client.post(
        reverse("users:login"), {"username": user.username, "password": PASSWORD}
    )
    assert response.status_code == 302
    assert client.get(reverse("users:profile")).status_code == 200

    client.post(reverse("users:logout"))
    assert client.get(reverse("users:profile")).status_code == 302


def test_login_wrong_password(client, user):
    response = client.post(reverse("users:login"), {"username": user.username, "password": "x"})
    assert response.status_code == 200
    assert response.context["form"].errors


def test_profile_update(user_client, user):
    response = user_client.post(
        reverse("users:profile"),
        {
            "first_name": "Taras",
            "last_name": "",
            "email": user.email,
            "phone": "099",
            "address": "Lviv",
        },
    )
    assert response.status_code == 302
    user.refresh_from_db()
    assert user.first_name == "Taras"
    assert user.address == "Lviv"


def test_guest_buys_book(client, book, order_data):
    add_to_cart(client, book, 2)
    cart_page = client.get(reverse("cart:detail"))
    assert "Fluent Python" in cart_page.content.decode()

    response = client.post(reverse("orders:create"), order_data)
    order = Order.objects.get()
    assert response.url == reverse("orders:created", args=[order.id])
    assert order.user is None
    assert order.get_total_price() == 2000
    assert Book.objects.get(pk=book.pk).stock == 3
    assert len(mail.outbox) == 1
    # кошик після замовлення порожній
    assert len(client.get(reverse("cart:detail")).context["cart"]) == 0


def test_logged_user_checkout_has_initial_data(user_client, user, book):
    add_to_cart(user_client, book)
    response = user_client.get(reverse("orders:create"))
    assert response.context["form"].initial["email"] == user.email


def test_user_sees_own_orders(user_client, user, book, order_data):
    add_to_cart(user_client, book)
    user_client.post(reverse("orders:create"), order_data)
    other_order = OrderFactory()

    response = user_client.get(reverse("orders:my_orders"))
    orders = list(response.context["orders"])
    assert len(orders) == 1
    assert orders[0].user == user
    assert other_order not in orders


def test_other_user_cannot_see_order(client, user_client, book, order_data):
    add_to_cart(user_client, book)
    user_client.post(reverse("orders:create"), order_data)
    order = Order.objects.get()

    response = client.get(reverse("orders:created", args=[order.id]))
    assert response.status_code == 302


def test_checkout_with_empty_cart(client):
    response = client.get(reverse("orders:create"))
    assert response.url == reverse("catalog:book_list")


def test_out_of_stock_book_not_added(client):
    book = BookFactory(stock=0)
    add_to_cart(client, book)
    assert len(client.get(reverse("cart:detail")).context["cart"]) == 0


def test_stock_changed_before_checkout(client, book, order_data):
    add_to_cart(client, book, 5)
    Book.objects.filter(pk=book.pk).update(stock=1)

    response = client.post(reverse("orders:create"), order_data)

    assert response.url == reverse("cart:detail")
    assert Order.objects.count() == 0
    assert len(mail.outbox) == 0


def test_payment_flow(client, book, order_data, settings):
    settings.STRIPE_SECRET_KEY = "sk_test_123"
    add_to_cart(client, book)
    client.post(reverse("orders:create"), order_data)
    order = Order.objects.get()

    fake_session = mock.Mock(id="cs_test_1", url="https://checkout.stripe.com/c/pay/cs_test_1")
    with mock.patch("stripe.checkout.Session.create", return_value=fake_session):
        response = client.post(reverse("orders:payment_start", args=[order.id]))
    assert response.url == fake_session.url

    with mock.patch("stripe.checkout.Session.retrieve") as retrieve:
        retrieve.return_value = mock.Mock(payment_status="paid")
        response = client.get(reverse("orders:payment_success"), {"session_id": "cs_test_1"})
    assert response.status_code == 200
    order.refresh_from_db()
    assert order.status == Order.Status.PAID


def test_payment_not_finished(client, settings):
    settings.STRIPE_SECRET_KEY = "sk_test_123"
    order = OrderFactory(stripe_session_id="cs_test_2")
    with mock.patch("stripe.checkout.Session.retrieve") as retrieve:
        retrieve.return_value = mock.Mock(payment_status="unpaid")
        client.get(reverse("orders:payment_success"), {"session_id": "cs_test_2"})
    order.refresh_from_db()
    assert order.status == Order.Status.NEW


def test_payment_without_stripe_keys(client, book, order_data):
    add_to_cart(client, book)
    client.post(reverse("orders:create"), order_data)
    order = Order.objects.get()

    response = client.post(reverse("orders:payment_start", args=[order.id]), follow=True)
    assert "Payment is not configured" in response.content.decode()


def test_stripe_error(client, book, order_data, settings):
    settings.STRIPE_SECRET_KEY = "sk_test_123"
    add_to_cart(client, book)
    client.post(reverse("orders:create"), order_data)
    order = Order.objects.get()

    error = stripe.error.APIConnectionError("no internet")
    with mock.patch("stripe.checkout.Session.create", side_effect=error):
        response = client.post(reverse("orders:payment_start", args=[order.id]), follow=True)
    assert "Payment service error" in response.content.decode()


def test_stripe_webhook_marks_order_paid(client, settings):
    settings.STRIPE_WEBHOOK_SECRET = "whsec_test"
    order = OrderFactory()
    OrderItemFactory(order=order)
    event = {
        "type": "checkout.session.completed",
        "data": {"object": {"metadata": {"order_id": str(order.id)}, "payment_status": "paid"}},
    }
    with mock.patch("stripe.Webhook.construct_event", return_value=event):
        response = client.post(
            reverse("orders:stripe_webhook"), data="{}", content_type="application/json"
        )
    assert response.status_code == 200
    order.refresh_from_db()
    assert order.status == Order.Status.PAID


def test_stripe_webhook_bad_signature(client, settings):
    settings.STRIPE_WEBHOOK_SECRET = "whsec_test"
    response = client.post(
        reverse("orders:stripe_webhook"),
        data="{}",
        content_type="application/json",
        HTTP_STRIPE_SIGNATURE="wrong",
    )
    assert response.status_code == 400


def test_manager_manages_books(manager_client, category):
    response = manager_client.post(
        reverse("catalog:book_create"),
        {"title": "New", "author": "Me", "price": "10", "stock": 1, "category": category.pk},
    )
    book = Book.objects.get(title="New")
    assert response.url == book.get_absolute_url()

    manager_client.post(
        reverse("catalog:book_update", args=[book.pk]),
        {"title": "New 2", "author": "Me", "price": "12", "stock": 1},
    )
    book.refresh_from_db()
    assert book.title == "New 2"

    manager_client.post(reverse("catalog:book_delete", args=[book.pk]))
    assert not Book.objects.filter(pk=book.pk).exists()


def test_customer_cannot_delete_book(client, book):
    customer = UserFactory()
    customer.groups.add(Group.objects.get_or_create(name="Customers")[0])
    client.force_login(customer)

    response = client.post(reverse("catalog:book_delete", args=[book.pk]))
    assert response.status_code == 403
    assert Book.objects.filter(pk=book.pk).exists()
