from rest_framework import permissions


class IsAdminOrReadOnly(permissions.BasePermission):
    """Читати можуть всі, змінювати - тільки адмін (is_staff)."""

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_staff)


class IsOwnerOrReadOnly(permissions.BasePermission):
    """Змінювати об'єкт може тільки його власник (або адмін), дивитись - всі хто має доступ."""

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        if request.user.is_staff:
            return True
        return obj.user_id == request.user.id
