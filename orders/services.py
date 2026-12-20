import logging

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.template.loader import render_to_string
from django.utils.translation import gettext as _

from catalog.models import Book

from .models import OrderItem

logger = logging.getLogger("orders")


class NotEnoughStock(Exception):
    pass


def create_order(form, cart, user=None):
    """Створює замовлення з кошика.

    Все в одній транзакції: якщо якоїсь книги не вистачає на складі,
    то не створиться ні замовлення, ні позиції, і склад не зміниться.
    """
    with transaction.atomic():
        order = form.save(commit=False)
        if user is not None and user.is_authenticated:
            order.user = user
        order.save()

        for item in cart:
            # блокуємо рядок книги, щоб два покупці одночасно не купили останню
            book = Book.objects.select_for_update().get(pk=item["book"].pk)
            if book.stock < item["quantity"]:
                raise NotEnoughStock(_('Not enough "%(title)s" in stock') % {"title": book.title})

            OrderItem.objects.create(
                order=order,
                book=book,
                price=book.price,
                quantity=item["quantity"],
            )
            book.stock -= item["quantity"]
            book.save(update_fields=["stock"])

    logger.info("Order %s created", order.id)
    return order


def send_order_created_email(order):
    message = render_to_string("emails/order_created.txt", {"order": order})
    send_mail(
        subject=f"Bookstore - order #{order.id}",
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[order.email],
    )
    logger.info("Email for order %s sent to %s", order.id, order.email)
