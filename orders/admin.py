
from django.contrib import admin
from .models import Order, OrderItem


# ===================================
# ORDER ITEM INLINE
# ===================================

class OrderItemInline(admin.TabularInline):

    model = OrderItem
    extra = 0
    can_delete = False

    fields = (
        'product',
        'quantity',
        'unit_price',
        'line_total',
    )

    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# ===================================
# ORDER ADMIN
# ===================================

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'customer_name',
        'customer_email',
        'customer_phone',
        'total_price',
        'payment_method',
        'delivery_time',
        'status',
        'created_at',
    )

    list_filter = (
        'status',
        'payment_method',
        'delivery_time',
        'created_at',
    )

    search_fields = (
        '=id',
        'customer_name',
        'customer_email',
        'customer_phone',
        'customer__username',
        'customer_address',
    )

    readonly_fields = (
        'customer',
        'customer_name',
        'customer_email',
        'customer_phone',
        'customer_address',
        'payment_method',
        'delivery_time',
        'total_price',
        'status',
        'created_at',
        'updated_at',
        'confirmed_at',
        'preparing_at',
        'ready_at',
        'completed_at',
        'cancelled_at',
    )

    fieldsets = (

        ('Customer Information', {
            'fields': (
                'customer',
                'customer_name',
                'customer_email',
                'customer_phone',
                'customer_address',
            )
        }),

        ('Order Information', {
            'fields': (
                'status',
                'total_price',
                'payment_method',
                'delivery_time',
            )
        }),

        ('Order Timeline', {
            'fields': (
                'created_at',
                'updated_at',
                'confirmed_at',
                'preparing_at',
                'ready_at',
                'completed_at',
                'cancelled_at',
            )
        }),

    )

    inlines = [OrderItemInline]

    ordering = ('-created_at',)

    date_hierarchy = 'created_at'

    list_per_page = 25

    actions = None

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
