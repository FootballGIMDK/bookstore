from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("create/", views.order_create, name="create"),
    path("my/", views.my_orders, name="my_orders"),
    path("<int:order_id>/", views.order_created, name="created"),
    path("<int:order_id>/pay/", views.payment_start, name="payment_start"),
    path("payment/success/", views.payment_success, name="payment_success"),
    path("payment/cancel/", views.payment_cancel, name="payment_cancel"),
    path("stripe/webhook/", views.stripe_webhook, name="stripe_webhook"),
]
