
from datetime import datetime, timedelta, time
from django.utils import timezone
from django.core.exceptions import ValidationError

from .models import Table, Reservation
from django.db import transaction, OperationalError


# ===================================
# RESERVATION SETTINGS
# ===================================

RESERVATION_DURATION = timedelta(minutes=90)

OPENING_TIME = time(12, 0)
LAST_RESERVATION_TIME = time(22, 30)

MAX_GUESTS = 6

BLOCKING_STATUSES = [
    'pending',
    'confirmed',
]


# ===================================
# VALIDATE RESERVATION REQUEST
# ===================================

def validate_reservation(start_time, number_of_guests):

    if timezone.is_naive(start_time):
        raise ValidationError(
            "Reservation time must include timezone information."
        )

    if start_time <= timezone.now():
        raise ValidationError(
            "Reservations must be made for a future date and time."
        )

    if number_of_guests < 1 or number_of_guests > MAX_GUESTS:
        raise ValidationError(
            "Reservations must be for 1 to 6 guests."
        )

    local_start = timezone.localtime(start_time)
    selected_time = local_start.time()

    if not OPENING_TIME <= selected_time <= LAST_RESERVATION_TIME:
        raise ValidationError(
            "Reservations are available from 12:00 to 22:30."
        )

    if (
        local_start.minute not in (0, 30)
        or local_start.second != 0
        or local_start.microsecond != 0
    ):
        raise ValidationError(
            "Please select a valid 30-minute time slot."
        )


# ===================================
# GET AVAILABLE TABLES
# ===================================

def get_available_tables(start_time, number_of_guests):

    validate_reservation(start_time, number_of_guests)

    end_time = start_time + RESERVATION_DURATION

    occupied_tables = Reservation.objects.filter(
        status__in=BLOCKING_STATUSES,
        start_time__lt=end_time,
        end_time__gt=start_time,
    ).values_list('table_id', flat=True)

    available_tables = Table.objects.filter(
        is_active=True,
        capacity__gte=number_of_guests,
    ).exclude(
        id__in=occupied_tables
    ).order_by(
        'capacity',
        'table_number'
    )

    return available_tables


# ===================================
# FIND BEST AVAILABLE TABLE
# ===================================

def find_best_table(start_time, number_of_guests):

    available_tables = get_available_tables(
        start_time,
        number_of_guests
    )

    return available_tables.first()


# ===================================
# CREATE RESERVATION
# ===================================

def create_reservation(
    full_name,
    email,
    phone,
    start_time,
    number_of_guests,
    special_requests='',
    customer=None,
):

    validate_reservation(
        start_time,
        number_of_guests
    )

    try:

        with transaction.atomic():

            # Lock suitable tables

            candidate_tables = list(
                Table.objects.select_for_update()
                .filter(
                    is_active=True,
                    capacity__gte=number_of_guests,
                )
                .order_by('capacity', 'table_number')
            )

            end_time = start_time + RESERVATION_DURATION

            selected_table = None

            # Check availability again

            for table in candidate_tables:

                has_conflict = Reservation.objects.filter(
                    table=table,
                    status__in=BLOCKING_STATUSES,
                    start_time__lt=end_time,
                    end_time__gt=start_time,
                ).exists()

                if not has_conflict:

                    selected_table = table
                    break

            # No available table

            if selected_table is None:

                raise ValidationError(
                    "No available tables for the selected time."
                )

            # Create reservation

            reservation = Reservation.objects.create(
                table=selected_table,
                customer=customer,
                full_name=full_name,
                email=email,
                phone=phone,
                start_time=start_time,
                number_of_guests=number_of_guests,
                special_requests=special_requests,
                status='pending',
            )

            return reservation

    except OperationalError as error:

        if 'database is locked' in str(error).lower():

            raise ValidationError(
                "The reservation system is busy. "
                "Please try again."
            ) from error

        raise


# ===================================
# GET AVAILABLE TIME SLOTS
# ===================================

def get_available_time_slots(reservation_date, number_of_guests):

    if reservation_date < timezone.localdate():
        raise ValidationError(
            "You cannot select a past date."
        )

    if not 1 <= number_of_guests <= MAX_GUESTS:
        raise ValidationError(
            "Reservations must be for 1 to 6 guests."
        )

    slots = []

    current_time = timezone.make_aware(
        datetime.combine(
            reservation_date,
            OPENING_TIME
        )
    )

    last_time = timezone.make_aware(
        datetime.combine(
            reservation_date,
            LAST_RESERVATION_TIME
        )
    )

    now = timezone.now()

    while current_time <= last_time:

        if current_time > now:

            available_tables = get_available_tables(
                current_time,
                number_of_guests
            )

            available_count = available_tables.count()

            slots.append({
                'time': current_time.strftime('%H:%M'),
                'start_time': current_time.isoformat(),
                'available': available_count > 0,
                'available_tables': available_count,
            })

        current_time += timedelta(minutes=30)

    return slots



# ===================================
# CONFIRM RESERVATION
# ===================================

def confirm_reservation(reservation_id):

    now = timezone.now()

    updated = Reservation.objects.filter(
        id=reservation_id,
        status='pending',
        start_time__gt=now,
    ).update(
        status='confirmed',
        updated_at=now,
    )

    if not updated:

        raise ValidationError(
            "This reservation cannot be confirmed."
        )

    return Reservation.objects.get(
        id=reservation_id
    )


# ===================================
# CANCEL RESERVATION
# ===================================

def cancel_reservation(reservation_id):

    now = timezone.now()

    updated = Reservation.objects.filter(
        id=reservation_id,
        status__in=['pending', 'confirmed'],
        start_time__gt=now,
    ).update(
        status='cancelled',
        updated_at=now,
    )

    if not updated:

        raise ValidationError(
            "This reservation cannot be cancelled."
        )

    return Reservation.objects.get(
        id=reservation_id
    )


# ===================================
# COMPLETE RESERVATION
# ===================================

def complete_reservation(reservation_id):

    now = timezone.now()

    updated = Reservation.objects.filter(
        id=reservation_id,
        status='confirmed',
        end_time__lte=now,
    ).update(
        status='completed',
        updated_at=now,
    )

    if not updated:

        raise ValidationError(
            "Only confirmed reservations that have ended "
            "can be completed."
        )

    return Reservation.objects.get(
        id=reservation_id
    )


# ===================================
# MARK RESERVATION AS NO SHOW
# ===================================

def mark_reservation_no_show(reservation_id):

    now = timezone.now()

    updated = Reservation.objects.filter(
        id=reservation_id,
        status='confirmed',
        start_time__lte=now - timedelta(minutes=15),
    ).update(
        status='no_show',
        updated_at=now,
    )

    if not updated:

        raise ValidationError(
            "A reservation can be marked as No Show "
            "15 minutes after its scheduled start time."
        )

    return Reservation.objects.get(
        id=reservation_id
    )

