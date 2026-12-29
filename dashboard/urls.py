from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [

    # ===================================
    # OVERVIEW
    # ===================================

    path(
        '',
        views.overview,
        name='overview'
    ),


    # ===================================
    # RESERVATIONS
    # ===================================

    path(
        'reservations/',
        views.reservation_list,
        name='reservations'
    ),

    path(
        'reservations/<int:reservation_id>/action/',
        views.reservation_action,
        name='reservation-action'
    ),


    # ===================================
    # TABLE MANAGEMENT
    # ===================================

    path(
        'tables/',
        views.table_list,
        name='tables'
    ),

    path(
        'tables/add/',
        views.table_create,
        name='table-create'
    ),

    path(
        'tables/<int:table_id>/edit/',
        views.table_edit,
        name='table-edit'
    ),

    path(
        'tables/<int:table_id>/action/',
        views.table_action,
        name='table-action'
    ),

    path(
        'tables/availability/',
        views.table_availability,
        name='table-availability'
    ),

    path(
        'tables/<int:table_id>/schedule/',
        views.table_schedule,
        name='table-schedule'
    ),


    # ===================================
    # ORDER MANAGEMENT
    # ===================================

    path(
        'orders/',
        views.order_list,
        name='orders'
    ),

    path(
        'orders/<int:order_id>/action/',
        views.order_action,
        name='order-action'
    ),

    path(
        'orders/<int:order_id>/',
        views.order_detail,
        name='order-detail'
    ),


    # ===================================
    # PRODUCT MANAGEMENT
    # ===================================

    path(
        'products/',
        views.product_list,
        name='products'
    ),

    path(
        'products/add/',
        views.product_create,
        name='product-create'
    ),

    path(
    'products/<int:product_id>/edit/',
    views.product_edit,
    name='product-edit'
    ),

]