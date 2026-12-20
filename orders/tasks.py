import csv
import logging
from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.core.mail import mail_admins
from django.db.models import Count, F, Sum
from django.utils import timezone

from .models import Order, OrderItem
from .services import send_order_created_email

logger = logging.getLogger("orders")


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_order_email_task(self, order_id):
    """Лист покупцю після створення замовлення. Якщо пошта не працює - пробуємо ще 3 рази."""
    order = Order.objects.filter(id=order_id).first()
    if order is None:
        return "order not found"
    try:
        send_order_created_email(order)
    except Exception as error:
        logger.warning("Email for order %s failed, retry: %s", order_id, error)
        raise self.retry(exc=error) from error
    return f"email sent for order {order_id}"


@shared_task
def generate_sales_report(days=1):
    """Звіт по продажах за останні дні: CSV файл у media/reports/ і лист адмінам."""
    since = timezone.now() - timedelta(days=days)
    paid = [Order.Status.PAID, Order.Status.SHIPPED]

    rows = (
        OrderItem.objects.filter(order__created_at__gte=since, order__status__in=paid)
        .values("book__title")
        .annotate(
            sold=Sum("quantity"),
            revenue=Sum(F("price") * F("quantity")),
            orders=Count("order", distinct=True),
        )
        .order_by("-revenue")
    )

    reports_dir = settings.MEDIA_ROOT / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    path = reports_dir / f"sales_{timezone.localdate():%Y-%m-%d}.csv"

    total = 0
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["book", "sold", "orders", "revenue"])
        for row in rows:
            writer.writerow([row["book__title"], row["sold"], row["orders"], row["revenue"]])
            total += row["revenue"]

    mail_admins(
        subject=f"Sales report for {days} day(s)",
        message=f"Revenue: {total} UAH. Report file: {path.name}",
    )
    logger.info("Sales report created: %s", path)
    return str(path)
