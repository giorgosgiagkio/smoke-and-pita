from django.urls import path,include
from . import views

urlpatterns = [
    path('create/', views.OrderCreateAPIView.as_view(), name='order-create'),
    path('stats/', views.OrderStatsAPIView.as_view(), name='order-stats'),
    path('checkout/', views.checkout, name='checkout'),
]