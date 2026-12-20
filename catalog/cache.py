from django.conf import settings
from django.core.cache import cache
from django.core.cache.utils import make_template_fragment_key

from .models import Book

BOOK_CACHE_TIMEOUT = 60 * 15


def book_cache_key(pk):
    return f"book:{pk}"


def get_book_cached(pk):
    """Low-level кеш: книга з категорією для сторінки книги."""
    key = book_cache_key(pk)
    book = cache.get(key)
    if book is None:
        book = Book.objects.select_related("category").filter(pk=pk).first()
        if book is not None:
            cache.set(key, book, BOOK_CACHE_TIMEOUT)
    return book


def invalidate_book(pk):
    """Видаляє з кешу все, що стосується однієї книги."""
    keys = [book_cache_key(pk)]
    for language, _name in settings.LANGUAGES:
        keys.append(make_template_fragment_key("book_card", [pk, language]))
    cache.delete_many(keys)
