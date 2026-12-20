from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.utils.translation import gettext as _

from catalog.models import Book

from .cart import Cart


def cart_detail(request):
    cart = Cart(request)
    return render(request, "cart/detail.html", {"cart": cart})


@require_POST
def cart_add(request, book_id):
    cart = Cart(request)
    book = get_object_or_404(Book, id=book_id)

    if not book.in_stock:
        messages.error(request, _("This book is out of stock"))
        return redirect(book.get_absolute_url())

    try:
        quantity = int(request.POST.get("quantity", 1))
    except ValueError:
        quantity = 1
    override = request.POST.get("override") == "1"

    cart.add(book, quantity=quantity, override_quantity=override)
    if not override:
        messages.success(request, _('"%(title)s" added to cart') % {"title": book.title})
    return redirect("cart:detail")


@require_POST
def cart_remove(request, book_id):
    cart = Cart(request)
    book = get_object_or_404(Book, id=book_id)
    cart.remove(book)
    return redirect("cart:detail")


@require_POST
def cart_clear(request):
    Cart(request).clear()
    return redirect("cart:detail")
