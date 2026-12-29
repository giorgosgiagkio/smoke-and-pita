from decimal import Decimal
from django.db.models import Count, Sum, Avg, Q

from orders.models import Order
from products.models import Product
from datetime import datetime, timedelta

from reservations.services import (
    OPENING_TIME,
    LAST_RESERVATION_TIME,
)
from reservations.services import RESERVATION_DURATION
from django.db import transaction, IntegrityError, OperationalError
from django.core.exceptions import ValidationError
from django.utils import timezone

from foodspot.translation_service import translate_text, TranslationServiceError

from reservations.models import Table, Reservation

from reservations.services import (
    BLOCKING_STATUSES,
    MAX_GUESTS,
)


# ===================================
# VALIDATE TABLE DATA
# ===================================

def validate_table_data(table_number, capacity):

    if table_number < 1:

        raise ValidationError(
            "Table number must be greater than zero."
        )

    if not 1 <= capacity <= MAX_GUESTS:

        raise ValidationError(
            f"Table capacity must be between "
            f"1 and {MAX_GUESTS} guests."
        )


# ===================================
# GET ACTIVE RESERVATIONS
# ===================================

def get_active_table_reservations(table):

    return Reservation.objects.filter(

        table=table,

        status__in=BLOCKING_STATUSES,

        end_time__gt=timezone.now(),

    )


# ===================================
# VALIDATE TABLE CHANGES
# ===================================

def validate_table_changes(
    table,
    table_number,
    capacity,
    is_active,
):

    validate_table_data(
        table_number,
        capacity
    )

    active_reservations = (
        get_active_table_reservations(table)
    )

    # Prevent deactivation

    if not is_active:

        if active_reservations.exists():

            raise ValidationError(
                "This table cannot be deactivated "
                "because it has active reservations."
            )

    # Prevent incompatible capacity changes

    if active_reservations.filter(
        number_of_guests__gt=capacity
    ).exists():

        raise ValidationError(
            "The new capacity is too small for "
            "an existing active reservation."
        )


# ===================================
# CREATE TABLE
# ===================================

def create_table(
    table_number,
    capacity,
    is_active=True,
):

    validate_table_data(
        table_number,
        capacity
    )

    try:

        with transaction.atomic():

            table = Table(

                table_number=table_number,

                capacity=capacity,

                is_active=is_active,

            )

            table.full_clean()

            table.save()

            return table

    except IntegrityError as error:

        raise ValidationError(
            "A table with this number already exists."
        ) from error

    except OperationalError as error:

        if 'database is locked' in str(error).lower():

            raise ValidationError(
                "The system is busy. Please try again."
            ) from error

        raise


# ===================================
# UPDATE TABLE
# ===================================

def update_table(
    table_id,
    table_number,
    capacity,
    is_active,
):

    try:

        with transaction.atomic():

            table = Table.objects.select_for_update().get(
                id=table_id
            )

            validate_table_changes(
                table,
                table_number,
                capacity,
                is_active,
            )

            table.table_number = table_number

            table.capacity = capacity

            table.is_active = is_active

            table.full_clean()

            table.save()

            return table

    except Table.DoesNotExist as error:

        raise ValidationError(
            "Table not found."
        ) from error

    except IntegrityError as error:

        raise ValidationError(
            "A table with this number already exists."
        ) from error

    except OperationalError as error:

        if 'database is locked' in str(error).lower():

            raise ValidationError(
                "The system is busy. Please try again."
            ) from error

        raise


# ===================================
# ACTIVATE / DEACTIVATE TABLE
# ===================================

def set_table_active(table_id, is_active):

    try:

        with transaction.atomic():

            table = Table.objects.select_for_update().get(
                id=table_id
            )

            if not is_active:

                active_reservations = (
                    get_active_table_reservations(table)
                )

                if active_reservations.exists():

                    raise ValidationError(
                        "This table cannot be deactivated "
                        "because it has active reservations."
                    )

            table.is_active = is_active

            table.save(
                update_fields=['is_active']
            )

            return table

    except Table.DoesNotExist as error:

        raise ValidationError(
            "Table not found."
        ) from error

    except OperationalError as error:

        if 'database is locked' in str(error).lower():

            raise ValidationError(
                "The system is busy. Please try again."
            ) from error

        raise

# ===================================
# TABLE AVAILABILITY
# ===================================

def get_table_availability(start_time):

    if timezone.is_naive(start_time):

        raise ValidationError(
            "The selected time must include timezone information."
        )

    end_time = start_time + RESERVATION_DURATION

    tables = Table.objects.all().order_by(
        'table_number'
    )

    # ===================================
    # FIND OVERLAPPING RESERVATIONS
    # ===================================

    reservations = Reservation.objects.filter(

        status__in=BLOCKING_STATUSES,

        start_time__lt=end_time,

        end_time__gt=start_time,

    ).order_by('start_time', 'id')


    # ===================================
    # GROUP RESERVATIONS BY TABLE
    # ===================================

    reservation_lookup = {}

    for reservation in reservations:

        reservation_lookup.setdefault(
            reservation.table_id,
            []
        ).append(reservation)


    # ===================================
    # AVAILABILITY STATISTICS
    # ===================================

    statistics = {

        'available': 0,

        'pending': 0,

        'reserved': 0,

        'inactive': 0,

        'available_seats': 0,

    }

    table_availability = []


    # ===================================
    # DETERMINE TABLE STATUS
    # ===================================

    for table in tables:

        table_reservations = reservation_lookup.get(
            table.id,
            []
        )

        if not table.is_active:

            status = 'inactive'

        elif any(
            reservation.status == 'confirmed'
            for reservation in table_reservations
        ):

            status = 'reserved'

        elif table_reservations:

            status = 'pending'

        else:

            status = 'available'

            statistics['available_seats'] += (
                table.capacity
            )


        statistics[status] += 1

        table_availability.append({

            'table': table,

            'status': status,

            'reservations': table_reservations,

        })


    # ===================================
    # RETURN RESULTS
    # ===================================

    return {

        'start_time': start_time,

        'end_time': end_time,

        'tables': table_availability,

        'statistics': statistics,

        'total_tables': len(table_availability),

    }

# ===================================
# TABLE DAILY RESERVATION SCHEDULE
# ===================================

def get_table_schedule(table_id, selected_date):

    try:

        table = Table.objects.get(id=table_id)

    except Table.DoesNotExist as error:

        raise ValidationError(
            "Table not found."
        ) from error


    # ===================================
    # RESTAURANT OPERATING HOURS
    # ===================================

    opening_datetime = timezone.make_aware(

        datetime.combine(
            selected_date,
            OPENING_TIME
        )

    )

    closing_datetime = timezone.make_aware(

        datetime.combine(
            selected_date,
            LAST_RESERVATION_TIME
        )

    ) + RESERVATION_DURATION


    # ===================================
    # GET DAILY RESERVATIONS
    # ===================================

    reservations = list(

        Reservation.objects.filter(

            table=table,

            start_time__lt=closing_datetime,

            end_time__gt=opening_datetime,

        ).order_by('start_time', 'id')

    )


    # ===================================
    # STATISTICS
    # ===================================

    statistics = {

        'total_reservations': len(reservations),

        'pending': 0,

        'confirmed': 0,

        'completed': 0,

        'cancelled': 0,

        'no_show': 0,

        'total_guests': 0,

        'reserved_minutes': 0,

        'occupancy_rate': 0,

    }

    reserved_intervals = []


    # ===================================
    # PROCESS RESERVATIONS
    # ===================================

    for reservation in reservations:

        statistics[reservation.status] += 1

        if reservation.status in (
            'pending',
            'confirmed',
            'completed',
        ):

            statistics['total_guests'] += (
                reservation.number_of_guests
            )

            interval_start = max(
                reservation.start_time,
                opening_datetime
            )

            interval_end = min(
                reservation.end_time,
                closing_datetime
            )

            reserved_intervals.append(
                (interval_start, interval_end)
            )


    # ===================================
    # MERGE OVERLAPPING INTERVALS
    # ===================================

    merged_intervals = []

    for start, end in sorted(reserved_intervals):

        if (
            not merged_intervals
            or start > merged_intervals[-1][1]
        ):

            merged_intervals.append([start, end])

        else:

            merged_intervals[-1][1] = max(
                merged_intervals[-1][1],
                end
            )


    # ===================================
    # RESERVED MINUTES
    # ===================================

    reserved_minutes = sum(

        (end - start).total_seconds() / 60

        for start, end in merged_intervals

    )

    operating_minutes = (

        closing_datetime - opening_datetime

    ).total_seconds() / 60


    # ===================================
    # OCCUPANCY RATE
    # ===================================

    statistics['reserved_minutes'] = round(
        reserved_minutes
    )

    if operating_minutes > 0:

        statistics['occupancy_rate'] = round(

            reserved_minutes
            / operating_minutes
            * 100,

            1

        )


    # ===================================
    # RETURN SCHEDULE
    # ===================================

    return {

        'table': table,

        'selected_date': selected_date,

        'opening_time': opening_datetime,

        'closing_time': closing_datetime,

        'reservations': reservations,

        'statistics': statistics,

        'operating_minutes': int(operating_minutes),

    }

# ===================================
# ORDER DASHBOARD STATISTICS
# ===================================

def get_order_dashboard_statistics():

    today = timezone.localdate()

    statistics = Order.objects.aggregate(

        today_orders=Count(
            'id',
            filter=Q(created_at__date=today)
        ),

        pending_orders=Count(
            'id',
            filter=Q(status='pending')
        ),

        confirmed_orders=Count(
            'id',
            filter=Q(status='confirmed')
        ),

        preparing_orders=Count(
            'id',
            filter=Q(status='preparing')
        ),

        ready_orders=Count(
            'id',
            filter=Q(status='ready')
        ),

        today_completed=Count(
            'id',
            filter=Q(
                status='completed',
                completed_at__date=today
            )
        ),

        today_cancelled=Count(
            'id',
            filter=Q(
                status='cancelled',
                cancelled_at__date=today
            )
        ),

        today_revenue=Sum(
            'total_price',
            filter=Q(
                status='completed',
                completed_at__date=today
            )
        ),

        today_average_order=Avg(
            'total_price',
            filter=Q(
                status='completed',
                completed_at__date=today
            )
        ),

        total_orders=Count('id'),

        total_revenue=Sum(
            'total_price',
            filter=Q(status='completed')
        ),

    )

    monetary_fields = [
        'today_revenue',
        'today_average_order',
        'total_revenue',
    ]

    for field in monetary_fields:

        statistics[field] = (
            statistics[field] or Decimal('0.00')
        ).quantize(Decimal('0.01'))

    statistics['active_orders'] = (
        statistics['pending_orders']
        + statistics['confirmed_orders']
        + statistics['preparing_orders']
        + statistics['ready_orders']
    )

    return statistics

# ===================================
# PRODUCT VALIDATION
# ===================================

_PRODUCT_TRANSLATION_FIELDS = {
    'name_en', 'name_el', 'description_en', 'description_el',
}

_PRODUCT_FIELDS = {
    'name', 'category', 'description', 'price', 'image', 'available',
} | _PRODUCT_TRANSLATION_FIELDS


def prepare_product_translations(
    data, *, source_language, manual_translations=None, source_values=None
):
    # Prepare localized fields before opening a database transaction.
    if source_language not in ('en', 'el'):
        raise ValidationError('Invalid translation language.')

    target_language = 'el' if source_language == 'en' else 'en'
    prepared = dict(data)
    manual_translations = manual_translations or {}
    source_values = source_values or {}
    missing = []

    for field in ('name', 'description'):
        source_changed = field in prepared
        manual_changed = field in manual_translations

        if not source_changed and not manual_changed:
            continue

        source_text = (
            prepared.pop(field) if source_changed
            else source_values.get(field)
        )

        if not isinstance(source_text, str) or not source_text.strip():
            raise ValidationError({field: 'This field is required.'})

        source_text = source_text.strip()

        if source_changed:
            prepared[f'{field}_{source_language}'] = source_text

        target_field = f'{field}_{target_language}'
        manual_text = manual_translations.get(field, '')

        if manual_text:
            if not isinstance(manual_text, str):
                raise ValidationError('Invalid translation value.')
            prepared[target_field] = manual_text.strip()
            continue

        try:
            translated = translate_text(
                source_text, source_language, target_language
            )

            if not isinstance(translated, str) or not translated.strip():
                raise TranslationServiceError('Empty translation.')

            translated = translated.strip()
            max_length = Product._meta.get_field(target_field).max_length

            if max_length and len(translated) > max_length:
                raise TranslationServiceError('Translation is too long.')

            prepared[target_field] = translated

        except TranslationServiceError:
            # Do not keep a potentially outdated opposite-language text.
            # Modeltranslation falls back to the original text instead.
            prepared[target_field] = None
            missing.append(field)

    return prepared, missing


def _apply_product_data(product, data):
    if set(data) - _PRODUCT_FIELDS:
        raise ValidationError('Invalid product fields.')

    for field, value in data.items():
        if field in ('name', 'description'):
            if not isinstance(value, str) or not value.strip():
                raise ValidationError({field: 'This field is required.'})
            value = value.strip()
        if field in _PRODUCT_TRANSLATION_FIELDS:
            if value is not None and not isinstance(value, str):
                raise ValidationError({field: 'Invalid translation value.'})
            value = value.strip() or None if isinstance(value, str) else None
        if field == 'available' and not isinstance(value, bool):
            raise ValidationError({'available': 'Invalid availability value.'})
        if field == 'image' and value is False:
            value = None
        setattr(product, field, value)

    product.full_clean()


# ===================================
# CREATE PRODUCT
# ===================================

def create_product(**data):
    try:
        with transaction.atomic():
            product = Product()
            _apply_product_data(product, data)
            product.save()
            return product
    except OperationalError as error:
        if 'database is locked' in str(error).lower():
            raise ValidationError('The system is busy. Please try again.') from error
        raise


# ===================================
# UPDATE PRODUCT
# ===================================

def update_product(product_id, **data):
    try:
        with transaction.atomic():
            product = Product.objects.select_for_update().get(pk=product_id)
            _apply_product_data(product, data)
            product.save()
            return product
    except Product.DoesNotExist as error:
        raise ValidationError('Product not found.') from error
    except OperationalError as error:
        if 'database is locked' in str(error).lower():
            raise ValidationError('The system is busy. Please try again.') from error
        raise


# ===================================
# PRODUCT AVAILABILITY
# ===================================

def set_product_available(product_id, available):
    if not isinstance(available, bool):
        raise ValidationError('Invalid availability value.')
    try:
        with transaction.atomic():
            product = Product.objects.select_for_update().get(pk=product_id)
            product.available = available
            product.save(update_fields=['available', 'updated_at'])
            return product
    except Product.DoesNotExist as error:
        raise ValidationError('Product not found.') from error
    except OperationalError as error:
        if 'database is locked' in str(error).lower():
            raise ValidationError('The system is busy. Please try again.') from error
        raise


# ===================================
# PRODUCT DASHBOARD STATISTICS
# ===================================

def get_product_dashboard_statistics():
    return Product.objects.aggregate(
        total_products=Count('id'),
        available_products=Count('id', filter=Q(available=True)),
        unavailable_products=Count('id', filter=Q(available=False)),
        offer_products=Count('id', filter=Q(is_on_offer=True)),
    )
