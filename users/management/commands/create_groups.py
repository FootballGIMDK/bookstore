from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

GROUPS = {
    # менеджер може керувати книгами і категоріями
    "Managers": [
        "add_book",
        "change_book",
        "delete_book",
        "view_book",
        "add_category",
        "change_category",
        "delete_category",
        "view_category",
    ],
    # звичайний покупець тільки дивиться
    "Customers": ["view_book", "view_category"],
}


class Command(BaseCommand):
    help = "Create groups Managers and Customers with permissions"

    def handle(self, *args, **options):
        for group_name, codenames in GROUPS.items():
            group, _ = Group.objects.get_or_create(name=group_name)
            permissions = Permission.objects.filter(
                content_type__app_label="catalog", codename__in=codenames
            )
            group.permissions.set(permissions)
            self.stdout.write(f"{group_name}: {permissions.count()} permissions")

        self.stdout.write(self.style.SUCCESS("Groups created"))
