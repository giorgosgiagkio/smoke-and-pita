
from django.urls import path
from . import views


urlpatterns = [

    path(
        '',
        views.contact,
        name='contact'
    ),

    path(
        'api/create/',
        views.ContactMessageCreateAPIView.as_view(),
        name='contact-message-create'
    ),

]
