from rest_framework import serializers

from cart.models import CartItem
from catalog.models import Book, Category
from orders.models import Order, OrderItem


class CategorySerializer(serializers.ModelSerializer):
    books_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "books_count"]


class BookShortSerializer(serializers.ModelSerializer):
    class Meta:
        model = Book
        fields = ["id", "title", "author", "price"]


class CategoryDetailSerializer(CategorySerializer):
    # nested: категорія разом з її книгами
    books = BookShortSerializer(many=True, read_only=True)

    class Meta(CategorySerializer.Meta):
        fields = CategorySerializer.Meta.fields + ["books"]


class BookSerializer(serializers.ModelSerializer):
    # читаємо категорію як об'єкт, а записуємо по id
    category = CategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(),
        source="category",
        write_only=True,
        required=False,
        allow_null=True,
    )
    in_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = Book
        fields = [
            "id",
            "title",
            "author",
            "price",
            "description",
            "stock",
            "in_stock",
            "category",
            "category_id",
            "created_at",
        ]
        read_only_fields = ["created_at"]

    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Price must be greater than 0")
        return value


class OrderItemSerializer(serializers.ModelSerializer):
    book = BookShortSerializer(read_only=True)
    cost = serializers.DecimalField(
        source="get_cost", max_digits=10, decimal_places=2, read_only=True
    )

    class Meta:
        model = OrderItem
        fields = ["id", "book", "price", "quantity", "cost"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    total_price = serializers.DecimalField(
        source="get_total_price", max_digits=10, decimal_places=2, read_only=True
    )
    user = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "user",
            "first_name",
            "last_name",
            "email",
            "phone",
            "address",
            "status",
            "items",
            "total_price",
            "created_at",
        ]
        # статус міняє тільки адмін через окремий endpoint
        read_only_fields = ["status", "created_at"]


class OrderStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Order.Status.choices)


class CartItemSerializer(serializers.ModelSerializer):
    book = BookShortSerializer(read_only=True)
    book_id = serializers.PrimaryKeyRelatedField(
        queryset=Book.objects.all(), source="book", write_only=True
    )
    cost = serializers.DecimalField(
        source="get_cost", max_digits=10, decimal_places=2, read_only=True
    )

    class Meta:
        model = CartItem
        fields = ["id", "book", "book_id", "quantity", "cost"]

    def validate_quantity(self, value):
        if value < 1:
            raise serializers.ValidationError("Quantity must be at least 1")
        return value

    def validate(self, attrs):
        book = attrs.get("book") or getattr(self.instance, "book", None)
        quantity = attrs.get("quantity", getattr(self.instance, "quantity", 1))
        if book and quantity > book.stock:
            raise serializers.ValidationError(
                {"quantity": f"Only {book.stock} items of this book in stock"}
            )
        return attrs


class CheckoutSerializer(serializers.ModelSerializer):
    """Контакти для оформлення замовлення з кошика."""

    class Meta:
        model = Order
        fields = ["first_name", "last_name", "email", "phone", "address"]
