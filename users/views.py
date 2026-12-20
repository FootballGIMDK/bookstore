import logging

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import Group
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView
from django.utils.translation import gettext as _

from .forms import ProfileForm, RegisterForm

logger = logging.getLogger("users")


class RegisterView(CreateView):
    """Реєстрація. Новий користувач потрапляє в групу Customers і одразу логіниться."""

    form_class = RegisterForm
    template_name = "users/register.html"
    success_url = reverse_lazy("catalog:book_list")

    def form_valid(self, form):
        response = super().form_valid(form)
        customers, created = Group.objects.get_or_create(name="Customers")
        self.object.groups.add(customers)
        login(self.request, self.object)
        logger.info("New user registered: %s", self.object.username)
        messages.success(self.request, _("Welcome! You are registered"))
        return response


class ProfileView(LoginRequiredMixin, UpdateView):
    """Редагування свого профілю."""

    form_class = ProfileForm
    template_name = "users/profile.html"
    success_url = reverse_lazy("users:profile")

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        messages.success(self.request, _("Profile was saved"))
        return super().form_valid(form)
