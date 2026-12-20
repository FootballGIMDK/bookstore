"""Коли книга або категорія змінюється - чистимо кеш, щоб не показувати старі дані."""

import logging

from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .cache import invalidate_book
from .models import Book, Category

logger = logging.getLogger("catalog")


@receiver([post_save, post_delete], sender=Book)
def book_changed(sender, instance, **kwargs):
    invalidate_book(instance.pk)
    logger.info("Cache cleared for book %s", instance.pk)


@receiver(post_save, sender=Category)
def category_changed(sender, instance, **kwargs):
    # назва категорії показується на картках і сторінках книг
    for pk in instance.books.values_list("pk", flat=True):
        invalidate_book(pk)
