from django.contrib import admin

# Register your models here.

from django.contrib import admin
from .models import Table, Reservation


# ===================================
# TABLE ADMIN
# ===================================

@admin.register(Table)
class TableAdmin(admin.ModelAdmin):

    list_display = (
        'table_number',
        'capacity',
        'is_active',
    )

    list_filter = (
        'capacity',
        'is_active',
    )

    search_fields = (
        'table_number',
    )

    list_editable = (
        'is_active',
    )

    ordering = (
        'table_number',
    )


# ===================================
# RESERVATION ADMIN
# ===================================

@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'full_name',
        'table',
        'number_of_guests',
        'start_time',
        'end_time',
        'status',
    )

    list_filter = (
        'status',
        'start_time',
        'table',
    )

    search_fields = (
        'full_name',
        'email',
        'phone',
    )

    readonly_fields = (
        'end_time',
        'created_at',
        'updated_at',
    )

    ordering = (
        '-start_time',
    )

    date_hierarchy = 'start_time'

    list_per_page = 25

    # Prevent manual changes until booking
    # validation is implemented.

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
