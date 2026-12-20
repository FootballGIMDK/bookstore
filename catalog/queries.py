from django.db.models import Avg, Count, Q, Sum

from .models import Book, Category


def cheap_books(max_price):
    return Book.objects.filter(price__lte=max_price).order_by("price")


def books_in_stock_by_author(author):
    return Book.objects.filter(author__icontains=author, stock__gt=0)


def search_books(text):
    # шукаємо і в назві, і в автору, і в описі
    return Book.objects.filter(
        Q(title__icontains=text) | Q(author__icontains=text) | Q(description__icontains=text)
    )


def books_not_in_category_or_out_of_stock(slug):
    return Book.objects.filter(~Q(category__slug=slug) | Q(stock=0))


def categories_with_stats():
    return Category.objects.annotate(
        books_count=Count("books"),
        avg_price=Avg("books__price"),
        total_stock=Sum("books__stock"),
    ).order_by("-books_count")


def popular_categories(min_books=2):
    return categories_with_stats().filter(books_count__gte=min_books)
