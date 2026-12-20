import stripe
from django.conf import settings


def create_checkout_session(order, success_url, cancel_url):
    stripe.api_key = settings.STRIPE_SECRET_KEY

    line_items = []
    for item in order.items.select_related("book"):
        line_items.append(
            {
                "price_data": {
                    "currency": settings.STRIPE_CURRENCY,
                    # stripe хоче суму в копійках
                    "unit_amount": int(item.price * 100),
                    "product_data": {"name": item.book.title},
                },
                "quantity": item.quantity,
            }
        )

    session = stripe.checkout.Session.create(
        mode="payment",
        line_items=line_items,
        customer_email=order.email,
        client_reference_id=str(order.id),
        metadata={"order_id": str(order.id)},
        success_url=success_url + "?session_id={CHECKOUT_SESSION_ID}",
        cancel_url=cancel_url,
    )
    return session


def is_session_paid(session_id):
    stripe.api_key = settings.STRIPE_SECRET_KEY
    session = stripe.checkout.Session.retrieve(session_id)
    return session.payment_status == "paid"
