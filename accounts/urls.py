from django.urls import path, include
from . import views
from .views import CustomAuthToken

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('api/login/', CustomAuthToken.as_view(), name='api-login'),
]
