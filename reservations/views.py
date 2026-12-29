
from django.core.exceptions import ValidationError
from django.db import transaction
from .emails import (
    send_reservation_emails,
    send_cancellation_emails,
)
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework import status
from django.shortcuts import render
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from .models import Reservation
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST
from django.contrib import messages

from .serializers import (
    AvailabilitySerializer,
    ReservationCreateSerializer,
)

from .services import (
    get_available_time_slots,
    create_reservation,
)


# ===================================
# RESERVATION AVAILABILITY API
# ===================================

class AvailabilityAPIView(APIView):

    permission_classes = [AllowAny]

    def get(self, request):

        serializer = AvailabilitySerializer(
            data=request.query_params
        )

        serializer.is_valid(raise_exception=True)

        reservation_date = serializer.validated_data['date']
        number_of_guests = serializer.validated_data['guests']

        try:

            slots = get_available_time_slots(
                reservation_date,
                number_of_guests
            )

        except ValidationError as error:

            return Response(
                {'detail': error.messages},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response({

            'date': reservation_date.isoformat(),
            'guests': number_of_guests,
            'duration_minutes': 90,
            'slots': slots,

        }, status=status.HTTP_200_OK)


# ===================================
# RESERVATION CREATE API
# ===================================

class ReservationCreateAPIView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        serializer = ReservationCreateSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        customer = (
            request.user
            if request.user.is_authenticated
            else None
        )

        try:

            reservation = create_reservation(
                customer=customer,
                **serializer.validated_data
            )

        except ValidationError as error:

            return Response(
                {'detail': error.messages},
                status=status.HTTP_400_BAD_REQUEST
            )

        transaction.on_commit(
            lambda: send_reservation_emails(reservation)
        )

        response_serializer = ReservationCreateSerializer(
            reservation
        )

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED
        )
    # ===================================
    # RESERVATION PAGE
    # ===================================
    

def reservation_page(request):

    context = {
        'today': timezone.localdate().isoformat(),
    }

    return render(
        request,
        'reservations/reservation.html',
        context
)
# ===================================
# MY RESERVATIONS PAGE
# ===================================

@login_required
def my_reservations(request):

    now = timezone.now()

    reservations = Reservation.objects.filter(
        customer=request.user
    ).select_related('table')

    upcoming_reservations = reservations.filter(
        start_time__gt=now,
        status__in=['pending', 'confirmed']
    ).order_by('start_time')

    reservation_history = reservations.exclude(
        Q(start_time__gt=now) &
        Q(status__in=['pending', 'confirmed'])
    ).order_by('-start_time')

    context = {
        'upcoming_reservations': upcoming_reservations,
        'reservation_history': reservation_history,
    }

    return render(
        request,
        'reservations/my_reservations.html',
        context
    )
# ===================================
# CANCEL RESERVATION
# ===================================


# ===================================
# CANCEL RESERVATION
# ===================================

@login_required
@require_POST
def cancel_reservation(request, reservation_id):

    reservation = get_object_or_404(
        Reservation,
        id=reservation_id,
        customer=request.user
    )

    updated = Reservation.objects.filter(
        id=reservation.id,
        customer=request.user,
        start_time__gt=timezone.now(),
        status__in=['pending', 'confirmed']
    ).update(status='cancelled')

    if updated:

        reservation.status = 'cancelled'

        transaction.on_commit(
            lambda: send_cancellation_emails(reservation)
        )

        messages.success(
            request,
            'Your reservation has been cancelled successfully.'
        )

    else:

        messages.error(
            request,
            'This reservation cannot be cancelled.'
        )

    return redirect('my-reservations')
