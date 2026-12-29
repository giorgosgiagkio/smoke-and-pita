from django.urls import path
from . import views


urlpatterns = [

    path(
        '',
        views.reservation_page,
        name='reservation-page'
    ),

    path(
        'my-reservations/',
        views.my_reservations,
        name='my-reservations'
    ),

    path(
        'cancel/<int:reservation_id>/',
        views.cancel_reservation,
        name='reservation-cancel'
    ),

    path(
        'api/availability/',
        views.AvailabilityAPIView.as_view(),
        name='reservation-availability'
    ),

    path(
        'api/create/',
        views.ReservationCreateAPIView.as_view(),
        name='reservation-create'
    ),

]