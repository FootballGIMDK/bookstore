from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _


class User(AbstractUser):
    email = models.EmailField(_("email"), unique=True)
    phone = models.CharField(_("phone"), max_length=20, blank=True)
    address = models.CharField(_("address"), max_length=255, blank=True)

    def __str__(self):
        return self.username

    @property
    def is_manager(self):
        return self.is_superuser or self.groups.filter(name="Managers").exists()
