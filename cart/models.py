from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from catalog.models import Book


class CartItem(models.Model):
    """Кошик користувача в базі. Використовується в REST API, бо там немає сесії."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="cart_items",
        verbose_name=_("user"),
    )
    book = models.ForeignKey(Book, on_delete=models.CASCADE, verbose_name=_("book"))
    quantity = models.PositiveIntegerField(_("quantity"), default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["added_at"]
        verbose_name = _("cart item")
        verbose_name_plural = _("cart items")
        constraints = [
            models.UniqueConstraint(fields=["user", "book"], name="unique_book_in_cart"),
        ]

    def __str__(self):
        return f"{self.user} - {self.book.title} x {self.quantity}"

    def get_cost(self):
        return self.book.price * self.quantity
