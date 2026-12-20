from django.urls import path

from . import async_views, views

app_name = "catalog"

urlpatterns = [
    path("", views.BookListView.as_view(), name="book_list"),
    path("books/add/", views.BookCreateView.as_view(), name="book_create"),
    path("books/<int:pk>/", views.BookDetailView.as_view(), name="book_detail"),
    path("books/<int:pk>/edit/", views.BookUpdateView.as_view(), name="book_update"),
    path("books/<int:pk>/delete/", views.BookDeleteView.as_view(), name="book_delete"),
    # async views
    path("stats/", async_views.stats_view, name="stats"),
    path("api/search/", async_views.book_search_api, name="api_search"),
    path(
        "api/books/<int:pk>/availability/",
        async_views.book_availability,
        name="api_availability",
    ),
]
