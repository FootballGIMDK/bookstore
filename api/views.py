import logging

from django.db.models import Count
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import filters, mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response

from cart.models import CartItem
from catalog.models import Book, Category
from orders.models import Order
from orders.services import NotEnoughStock, create_order
from orders.tasks import send_order_email_task

from .filters import BookFilter, OrderFilter
from .permissions import IsAdminOrReadOnly, IsOwnerOrReadOnly
from .serializers import (
    BookSerializer,
    CartItemSerializer,
    CategoryDetailSerializer,
    CategorySerializer,
    CheckoutSerializer,
    OrderSerializer,
    OrderStatusSerializer,
)

logger = logging.getLogger("orders")


# view cache: список категорій і книг однаковий для всіх, кешуємо на 5 хвилин
API_LIST_CACHE = 60 * 5


@method_decorator(cache_page(API_LIST_CACHE), name="list")
class CategoryViewSet(viewsets.ModelViewSet):
    """Категорії. Читати можуть всі, змінювати - адмін."""

    queryset = Category.objects.annotate(books_count=Count("books")).order_by("name")
    permission_classes = [IsAdminOrReadOnly]
    lookup_field = "slug"
    search_fields = ["name"]
    filter_backends = [filters.SearchFilter]

    def get_serializer_class(self):
        if self.action == "retrieve":
            return CategoryDetailSerializer
        return CategorySerializer


@method_decorator(cache_page(API_LIST_CACHE), name="list")
class BookViewSet(viewsets.ModelViewSet):
    """Книги з фільтрами, пошуком і сортуванням. Змінювати - адмін."""

    queryset = Book.objects.select_related("category")
    serializer_class = BookSerializer
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = BookFilter
    search_fields = ["title", "author", "description"]
    ordering_fields = ["price", "title", "created_at", "stock"]


class OrderViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    """Замовлення. Користувач бачить тільки свої, адмін - всі.

    Створюється замовлення через /api/v1/cart/checkout/.
    """

    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_class = OrderFilter
    ordering_fields = ["created_at"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # для генерації документації
            return Order.objects.none()
        orders = Order.objects.select_related("user").prefetch_related("items__book")
        if self.request.user.is_staff:
            return orders
        return orders.filter(user=self.request.user)

    def update(self, request, *args, **kwargs):
        order = self.get_object()
        if order.status != Order.Status.NEW and not request.user.is_staff:
            return Response(
                {"detail": "Only new orders can be changed"}, status=status.HTTP_400_BAD_REQUEST
            )
        return super().update(request, *args, **kwargs)

    @extend_schema(request=OrderStatusSerializer, responses=OrderSerializer)
    @action(detail=True, methods=["post"], permission_classes=[IsAdminUser])
    def set_status(self, request, pk=None):
        """Змінити статус замовлення (тільки адмін)."""
        order = self.get_object()
        serializer = OrderStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order.status = serializer.validated_data["status"]
        order.save(update_fields=["status"])
        return Response(OrderSerializer(order).data)


class CartViewSet(viewsets.ModelViewSet):
    """Кошик поточного користувача."""

    serializer_class = CartItemSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None
    http_method_names = ["get", "post", "patch", "delete"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # для генерації документації
            return CartItem.objects.none()
        return CartItem.objects.filter(user=self.request.user).select_related("book")

    def create(self, request, *args, **kwargs):
        # якщо книга вже в кошику - збільшуємо кількість
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        book = serializer.validated_data["book"]
        quantity = serializer.validated_data.get("quantity", 1)

        item = CartItem.objects.filter(user=request.user, book=book).first()
        if item:
            serializer = self.get_serializer(item, data={"quantity": item.quantity + quantity},
                                             partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)

        serializer.save(user=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["delete"])
    def clear(self, request):
        """Очистити кошик."""
        self.get_queryset().delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(request=CheckoutSerializer, responses={201: OrderSerializer})
    @action(detail=False, methods=["post"])
    def checkout(self, request):
        """Оформити замовлення з усього кошика."""
        cart_items = list(self.get_queryset())
        if not cart_items:
            return Response({"detail": "Cart is empty"}, status=status.HTTP_400_BAD_REQUEST)

        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        items = [{"book": item.book, "quantity": item.quantity} for item in cart_items]
        try:
            order = create_order(serializer.validated_data, items, request.user)
        except NotEnoughStock as error:
            return Response({"detail": str(error)}, status=status.HTTP_400_BAD_REQUEST)

        self.get_queryset().delete()
        try:
            send_order_email_task.delay(order.id)
        except Exception:  # лист не повинен ламати замовлення
            logger.exception("Could not send email for order %s", order.id)
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)
