from asgiref.sync import sync_to_async
from django.db.models import Avg, Count, Max, Min, Sum
from django.http import Http404, JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import cache_page

from .models import Book, Category


async def stats_view(request):
    """Статистика магазину. Всі запити до БД асинхронні."""
    books_count = await Book.objects.acount()
    in_stock_count = await Book.objects.filter(stock__gt=0).acount()
    prices = await Book.objects.aaggregate(
        min_price=Min("price"),
        max_price=Max("price"),
        avg_price=Avg("price"),
        total_stock=Sum("stock"),
    )

    categories = []
    async for category in Category.objects.annotate(books_count=Count("books")):
        categories.append(category)

    context = {
        "books_count": books_count,
        "in_stock_count": in_stock_count,
        "prices": prices,
        "categories": categories,
    }
    # render сам по собі синхронний (сесія, користувач), тому через sync_to_async
    return await sync_to_async(render)(request, "catalog/stats.html", context)


@cache_page(60)
async def book_search_api(request):
    """Пошук книг для автодоповнення: /api/search/?q=..."""
    q = request.GET.get("q", "").strip()
    if len(q) < 2:
        return JsonResponse({"results": []})

    results = []
    async for book in Book.objects.filter(title__icontains=q).select_related("category")[:10]:
        results.append(
            {
                "id": book.id,
                "title": book.title,
                "author": book.author,
                "price": str(book.price),
                "category": book.category.name if book.category else None,
            }
        )
    return JsonResponse({"results": results})


async def book_availability(request, pk):
    """Чи є книга на складі: /api/books/<id>/availability/"""
    try:
        book = await Book.objects.aget(pk=pk)
    except Book.DoesNotExist as error:
        raise Http404("Book not found") from error

    return JsonResponse(
        {"id": book.id, "title": book.title, "stock": book.stock, "in_stock": book.in_stock}
    )
