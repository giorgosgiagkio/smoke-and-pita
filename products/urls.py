from django.urls import path
from . import views
from .views import ProductListAPIView


urlpatterns = [
    path('', views.home, name='home'),
    path('menu/', views.menu, name='menu'),
    path('product/<int:id>/', views.product_detail, name='product_detail'),
    path('add-to-cart/<int:id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/', views.cart, name='cart'),
    path('update_cart/<int:id>', views.update_cart, name='update_cart'),
    path('remove_from_cart/<int:id>', views.remove_from_cart, name='remove_from_cart'),
    path('products/', ProductListAPIView.as_view(), name='product-list'),
    path('products/<int:pk>/',views.ProductDetailAPIView.as_view(),name='product-detail'),
    path('products/create/',views.ProductCreateAPIView.as_view(),name='product-create'),
    path('products/update/<int:pk>/', views.ProductUpdateAPIView.as_view(), name='product-update'),
    path('products/delete/<int:pk>/', views.ProductDeleteAPIView.as_view(), name='product-delete'),
]