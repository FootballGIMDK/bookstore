from decimal import Decimal

import factory
from django.contrib.auth.models import Group, Permission

from catalog.models import Book, Category
from orders.models import Order, OrderItem
from users.models import User


class CategoryFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Category
        django_get_or_create = ["slug"]

    name = factory.Sequence(lambda n: f"Category {n}")
    slug = factory.Sequence(lambda n: f"category-{n}")


class BookFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Book

    title = factory.Sequence(lambda n: f"Book {n}")
    author = factory.Faker("name")
    price = Decimal("100.00")
    description = factory.Faker("sentence")
    stock = 10
    category = factory.SubFactory(CategoryFactory)


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User
        skip_postgeneration_save = True

    username = factory.Sequence(lambda n: f"user{n}")
    email = factory.Sequence(lambda n: f"user{n}@test.com")
    phone = "0501234567"
    password = factory.PostGenerationMethodCall("set_password", "Test-pass-123")

    @factory.post_generation
    def save_password(obj, create, extracted, **kwargs):
        if create:
            obj.save()


class ManagerFactory(UserFactory):
    @factory.post_generation
    def make_manager(obj, create, extracted, **kwargs):
        if not create:
            return
        group, _ = Group.objects.get_or_create(name="Managers")
        group.permissions.set(Permission.objects.filter(content_type__app_label="catalog"))
        obj.groups.add(group)


class OrderFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Order

    first_name = "Ivan"
    last_name = "Petrenko"
    email = "ivan@test.com"
    phone = "0501112233"
    address = "Kyiv, Khreshchatyk 1"


class OrderItemFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = OrderItem

    order = factory.SubFactory(OrderFactory)
    book = factory.SubFactory(BookFactory)
    price = Decimal("100.00")
    quantity = 1
