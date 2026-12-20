from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ["username", "email", "phone", "is_staff", "date_joined"]
    list_filter = ["is_staff", "is_superuser", "is_active", "groups"]
    search_fields = ["username", "email", "phone"]
    fieldsets = UserAdmin.fieldsets + (("Contacts", {"fields": ("phone", "address")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Contacts", {"fields": ("email", "phone")}),)
