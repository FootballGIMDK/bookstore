from django.contrib import admin

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    raw_id_fields = ["book"]
    extra = 0
    readonly_fields = ["cost"]

    @admin.display(description="Cost")
    def cost(self, obj):
        if obj.pk:
            return obj.get_cost()
        return "-"


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["id", "first_name", "last_name", "email", "status", "total", "created_at"]
    list_filter = ["status", "created_at"]
    search_fields = ["id", "email", "last_name", "phone"]
    list_editable = ["status"]
    readonly_fields = ["stripe_session_id", "created_at", "updated_at"]
    inlines = [OrderItemInline]

    @admin.display(description="Total")
    def total(self, obj):
        return obj.get_total_price()
