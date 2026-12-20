import logging

import stripe
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.utils.translation import gettext as _

from cart.cart import Cart

from .forms import OrderCreateForm
from .models import Order
from .payments import create_checkout_session, is_session_paid
from .services import NotEnoughStock, create_order
from .tasks import send_order_email_task

logger = logging.getLogger("orders")


def order_create(request):
    """Оформлення замовлення з кошика: форма з контактами, створення замовлення і лист."""
    cart = Cart(request)
    if len(cart) == 0:
        messages.info(request, _("Your cart is empty"))
        return redirect("catalog:book_list")

    if request.method == "POST":
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            try:
                order = create_order(form.cleaned_data, cart, request.user)
            except NotEnoughStock as error:
                messages.error(request, str(error))
                return redirect("cart:detail")

            cart.clear()
            request.session["order_id"] = order.id
            try:
                # лист відправляє celery у фоні
                send_order_email_task.delay(order.id)
            except Exception:
                # замовлення вже створене, тому через пошту не показуємо помилку
                logger.exception("Could not send email for order %s", order.id)
            return redirect("orders:created", order_id=order.id)
    else:
        initial = {}
        if request.user.is_authenticated:
            user = request.user
            initial = {
                "first_name": user.first_name,
                "last_name": user.last_name,
                "email": user.email,
                "phone": user.phone,
                "address": user.address,
            }
        form = OrderCreateForm(initial=initial)

    return render(request, "orders/create.html", {"form": form, "cart": cart})


def get_own_order(request, order_id):
    """Повертає замовлення, якщо його можна дивитись цьому користувачу, інакше None."""
    # замовлення може дивитись власник або той, хто його щойно створив (гість)
    order = get_object_or_404(Order, id=order_id)
    is_owner = request.user.is_authenticated and order.user_id == request.user.id
    if not is_owner and request.session.get("order_id") != order.id:
        return None
    return order


def order_created(request, order_id):
    """Сторінка створеного замовлення з кнопкою оплати."""
    order = get_own_order(request, order_id)
    if order is None:
        return redirect("catalog:book_list")
    return render(
        request,
        "orders/created.html",
        {"order": order, "stripe_enabled": bool(settings.STRIPE_SECRET_KEY)},
    )


@require_POST
def payment_start(request, order_id):
    """Створює Stripe Checkout Session і перенаправляє користувача на сторінку оплати."""
    order = get_own_order(request, order_id)
    if order is None or order.is_paid:
        return redirect("catalog:book_list")

    if not settings.STRIPE_SECRET_KEY:
        messages.error(request, _("Payment is not configured"))
        return redirect("orders:created", order_id=order.id)

    try:
        session = create_checkout_session(
            order,
            success_url=request.build_absolute_uri(reverse("orders:payment_success")),
            cancel_url=request.build_absolute_uri(reverse("orders:payment_cancel")),
        )
    except stripe.error.StripeError as error:
        logger.error("Stripe error for order %s: %s", order.id, error)
        messages.error(request, _("Payment service error, try again later"))
        return redirect("orders:created", order_id=order.id)

    order.stripe_session_id = session.id
    order.save(update_fields=["stripe_session_id"])
    return redirect(session.url, permanent=False)


def payment_success(request):
    """Сюди Stripe повертає після оплати. Перевіряємо оплату і ставимо статус paid."""
    session_id = request.GET.get("session_id", "")
    order = Order.objects.filter(stripe_session_id=session_id).first()
    if not session_id or order is None:
        return redirect("catalog:book_list")

    if not order.is_paid and is_session_paid(session_id):
        order.status = Order.Status.PAID
        order.save(update_fields=["status"])
        logger.info("Order %s paid", order.id)

    return render(request, "orders/payment_success.html", {"order": order})


def payment_cancel(request):
    """Користувач скасував оплату на сторінці Stripe."""
    return render(request, "orders/payment_cancel.html")


@csrf_exempt
@require_POST
def stripe_webhook(request):
    """Stripe сам повідомляє про оплату, навіть якщо користувач закрив вкладку.

    Підпис запиту перевіряється секретом STRIPE_WEBHOOK_SECRET.
    """
    if not settings.STRIPE_WEBHOOK_SECRET:
        logger.error("Stripe webhook called but STRIPE_WEBHOOK_SECRET is not set")
        return HttpResponse(status=400)

    payload = request.body
    signature = request.headers.get("Stripe-Signature", "")
    try:
        event = stripe.Webhook.construct_event(
            payload, signature, settings.STRIPE_WEBHOOK_SECRET
        )
    except (ValueError, stripe.error.SignatureVerificationError):
        logger.warning("Stripe webhook with bad signature")
        return HttpResponse(status=400)

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        order_id = session.get("metadata", {}).get("order_id")
        if order_id and session.get("payment_status") == "paid":
            # оновлюємо тільки нові замовлення, щоб не зіпсувати статус "shipped"
            # і щоб повторний webhook нічого не міняв
            updated = Order.objects.filter(id=order_id, status=Order.Status.NEW).update(
                status=Order.Status.PAID
            )
            if updated:
                logger.info("Order %s paid (webhook)", order_id)

    return HttpResponse(status=200)


@login_required
def my_orders(request):
    """Список замовлень залогіненого користувача."""
    orders = request.user.orders.prefetch_related("items__book")
    return render(request, "orders/my_orders.html", {"orders": orders})
