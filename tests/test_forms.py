import pytest

from catalog.forms import BookForm
from orders.forms import OrderCreateForm
from users.forms import RegisterForm

from .factories import UserFactory

pytestmark = pytest.mark.django_db


def book_data(**kwargs):
    data = {"title": "New book", "author": "Author", "price": "150", "stock": 3}
    data.update(kwargs)
    return data


def test_book_form_valid(category):
    form = BookForm(data=book_data(category=category.pk))
    assert form.is_valid(), form.errors


@pytest.mark.parametrize("price", ["0", "-10"])
def test_book_form_price_must_be_positive(price):
    form = BookForm(data=book_data(price=price))
    assert not form.is_valid()
    assert "price" in form.errors


def test_book_form_title_required():
    form = BookForm(data=book_data(title=""))
    assert not form.is_valid()
    assert "title" in form.errors


def test_register_form_valid():
    form = RegisterForm(
        data={
            "username": "olena",
            "email": "olena@test.com",
            "phone": "",
            "password1": "Strong-pass-123",
            "password2": "Strong-pass-123",
        }
    )
    assert form.is_valid(), form.errors


def test_register_form_passwords_must_match():
    form = RegisterForm(
        data={
            "username": "olena",
            "email": "olena@test.com",
            "password1": "Strong-pass-123",
            "password2": "Other-pass-123",
        }
    )
    assert not form.is_valid()
    assert "password2" in form.errors


def test_register_form_email_unique():
    UserFactory(email="taken@test.com")
    form = RegisterForm(
        data={
            "username": "newuser",
            "email": "taken@test.com",
            "password1": "Strong-pass-123",
            "password2": "Strong-pass-123",
        }
    )
    assert not form.is_valid()
    assert "email" in form.errors


def test_order_form_invalid_email(order_data):
    order_data["email"] = "not-an-email"
    form = OrderCreateForm(data=order_data)
    assert not form.is_valid()
    assert "email" in form.errors
