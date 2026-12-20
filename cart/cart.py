from decimal import Decimal

from catalog.models import Book

CART_SESSION_KEY = "cart"


class Cart:
    """Кошик зберігається в сесії у вигляді {book_id: {"quantity": 1, "price": "100.00"}}."""

    def __init__(self, request):
        self.session = request.session
        cart = self.session.get(CART_SESSION_KEY)
        if cart is None:
            cart = self.session[CART_SESSION_KEY] = {}
        self.cart = cart

    def add(self, book, quantity=1, override_quantity=False):
        book_id = str(book.id)
        if book_id not in self.cart:
            self.cart[book_id] = {"quantity": 0, "price": str(book.price)}

        if override_quantity:
            self.cart[book_id]["quantity"] = quantity
        else:
            self.cart[book_id]["quantity"] += quantity

        # не можна покласти більше ніж є на складі
        if self.cart[book_id]["quantity"] > book.stock:
            self.cart[book_id]["quantity"] = book.stock
        if self.cart[book_id]["quantity"] <= 0:
            del self.cart[book_id]
        self.save()

    def remove(self, book):
        book_id = str(book.id)
        if book_id in self.cart:
            del self.cart[book_id]
            self.save()

    def clear(self):
        self.session[CART_SESSION_KEY] = {}
        self.cart = self.session[CART_SESSION_KEY]
        self.save()

    def save(self):
        self.session.modified = True

    def __iter__(self):
        books = Book.objects.filter(id__in=self.cart.keys())
        for book in books:
            item = self.cart[str(book.id)]
            price = Decimal(item["price"])
            yield {
                "book": book,
                "quantity": item["quantity"],
                "price": price,
                "total_price": price * item["quantity"],
            }

    def __len__(self):
        return sum(item["quantity"] for item in self.cart.values())

    def get_total_price(self):
        return sum(Decimal(item["price"]) * item["quantity"] for item in self.cart.values())
