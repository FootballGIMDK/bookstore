import logging

from django.contrib import messages
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.db.models import Q
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView
from django.utils.translation import gettext as _

from .forms import BookForm
from .models import Book, Category

logger = logging.getLogger("catalog")


class BookListView(ListView):
    model = Book
    template_name = "catalog/book_list.html"
    context_object_name = "books"
    paginate_by = 6

    def get_queryset(self):
        books = Book.objects.select_related("category")

        q = self.request.GET.get("q", "").strip()
        if q:
            books = books.filter(Q(title__icontains=q) | Q(author__icontains=q))

        category = self.request.GET.get("category")
        if category:
            books = books.filter(category__slug=category)

        min_price = self.request.GET.get("min_price")
        if min_price:
            books = books.filter(price__gte=min_price)

        max_price = self.request.GET.get("max_price")
        if max_price:
            books = books.filter(price__lte=max_price)

        if self.request.GET.get("in_stock"):
            books = books.filter(stock__gt=0)

        sort = self.request.GET.get("sort")
        if sort in ["price", "-price", "title", "-created_at"]:
            books = books.order_by(sort)

        return books

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = Category.objects.all()
        # щоб пагінація не губила фільтри
        params = self.request.GET.copy()
        params.pop("page", None)
        context["query_string"] = params.urlencode()
        return context


class BookDetailView(DetailView):
    model = Book
    template_name = "catalog/book_detail.html"
    context_object_name = "book"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        book = self.object
        context["same_category"] = Book.objects.filter(category=book.category).exclude(
            pk=book.pk
        )[:4]
        return context


class BookCreateView(PermissionRequiredMixin, CreateView):
    model = Book
    form_class = BookForm
    template_name = "catalog/book_form.html"
    permission_required = "catalog.add_book"

    def form_valid(self, form):
        response = super().form_valid(form)
        logger.info("Book %s created by %s", self.object.pk, self.request.user)
        messages.success(self.request, _("Book was added"))
        return response


class BookUpdateView(PermissionRequiredMixin, UpdateView):
    model = Book
    form_class = BookForm
    template_name = "catalog/book_form.html"
    permission_required = "catalog.change_book"

    def form_valid(self, form):
        logger.info("Book %s updated by %s", self.object.pk, self.request.user)
        messages.success(self.request, _("Book was updated"))
        return super().form_valid(form)


class BookDeleteView(PermissionRequiredMixin, DeleteView):
    model = Book
    template_name = "catalog/book_confirm_delete.html"
    success_url = reverse_lazy("catalog:book_list")
    permission_required = "catalog.delete_book"

    def form_valid(self, form):
        logger.warning("Book %s deleted by %s", self.object.pk, self.request.user)
        messages.success(self.request, _("Book was deleted"))
        return super().form_valid(form)
