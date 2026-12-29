
import calendar

from django.db.models import Count, Avg, Q
from django.db.models.functions import (
    ExtractIsoWeekDay,
    ExtractHour,
    ExtractMonth,
)

from reservations.models import Reservation


def get_reservation_analytics(year, month):

    all_reservations = Reservation.objects.all()

    reservations = all_reservations.filter(
        status__in=['confirmed', 'completed']
    )

    selected_month = reservations.filter(
        start_time__year=year,
        start_time__month=month
    )

    all_selected_month = all_reservations.filter(
        start_time__year=year,
        start_time__month=month
    )


    # ===================================
    # MONTHLY COMPARISON
    # ===================================

    if month == 1:
        previous_month = 12
        previous_year = year - 1
    else:
        previous_month = month - 1
        previous_year = year

    current_count = selected_month.count()

    previous_count = reservations.filter(
        start_time__year=previous_year,
        start_time__month=previous_month
    ).count()

    growth = None

    if previous_count > 0:

        growth = round(
            (current_count - previous_count)
            / previous_count * 100,
            1
        )


    # ===================================
    # MONTHLY RESERVATIONS
    # ===================================

    monthly_results = (
        reservations.filter(start_time__year=year)
        .annotate(month_number=ExtractMonth('start_time'))
        .values('month_number')
        .annotate(total=Count('id'))
        .order_by('month_number')
    )

    monthly_lookup = {
        item['month_number']: item['total']
        for item in monthly_results
    }

    monthly_labels = [
        calendar.month_abbr[i]
        for i in range(1, 13)
    ]

    monthly_values = [
        monthly_lookup.get(i, 0)
        for i in range(1, 13)
    ]


    # ===================================
    # RESERVATIONS BY DAY OF WEEK
    # ===================================

    weekday_results = (
        selected_month
        .annotate(day=ExtractIsoWeekDay('start_time'))
        .values('day')
        .annotate(total=Count('id'))
        .order_by('day')
    )

    weekday_lookup = {
        item['day']: item['total']
        for item in weekday_results
    }

    weekday_labels = list(calendar.day_name)

    weekday_values = [
        weekday_lookup.get(i, 0)
        for i in range(1, 8)
    ]


    # ===================================
    # BUSIEST DAY
    # ===================================

    busiest_day = None

    busiest_day_count = max(weekday_values)

    if busiest_day_count > 0:

        busiest_day = ', '.join(
            weekday_labels[i]
            for i, value in enumerate(weekday_values)
            if value == busiest_day_count
        )


    # ===================================
    # RESERVATIONS BY HOUR
    # ===================================

    hourly_results = (
        selected_month
        .annotate(hour=ExtractHour('start_time'))
        .values('hour')
        .annotate(total=Count('id'))
        .order_by('hour')
    )

    hourly_lookup = {
        item['hour']: item['total']
        for item in hourly_results
    }

    opening_hours = list(range(12, 24))

    hourly_labels = [
        f'{hour:02d}:00'
        for hour in opening_hours
    ]

    hourly_values = [
        hourly_lookup.get(hour, 0)
        for hour in opening_hours
    ]


    # ===================================
    # PEAK HOURS
    # ===================================

    peak_hour = None

    peak_hour_count = max(hourly_values)

    if peak_hour_count > 0:

        peak_hour = ', '.join(
            f'{hour:02d}:00 – {(hour + 1) % 24:02d}:00'
            for hour, value in zip(
                opening_hours,
                hourly_values
            )
            if value == peak_hour_count
        )


    # ===================================
    # AVERAGE GUESTS PER RESERVATION
    # ===================================

    average_guests = selected_month.aggregate(
        average=Avg('number_of_guests')
    )['average'] or 0


    # ===================================
    # RESERVATION PERFORMANCE
    # ===================================

    performance = all_selected_month.aggregate(

        total=Count('id'),

        pending=Count(
            'id',
            filter=Q(status='pending')
        ),

        confirmed=Count(
            'id',
            filter=Q(status='confirmed')
        ),

        completed=Count(
            'id',
            filter=Q(status='completed')
        ),

        cancelled=Count(
            'id',
            filter=Q(status='cancelled')
        ),

        no_show=Count(
            'id',
            filter=Q(status='no_show')
        ),

    )

    total_bookings = performance['total']

    pending_count = performance['pending']
    confirmed_count = performance['confirmed']
    completed_count = performance['completed']
    cancelled_count = performance['cancelled']
    no_show_count = performance['no_show']


    # ===================================
    # RESOLVED VISITS
    # ===================================

    resolved_visits = completed_count + no_show_count


    # ===================================
    # NO SHOW RATE
    # ===================================

    no_show_rate = (
        round(
            no_show_count / resolved_visits * 100,
            1
        )
        if resolved_visits > 0
        else None
    )


    # ===================================
    # ATTENDANCE RATE
    # ===================================

    attendance_rate = (
        round(
            completed_count / resolved_visits * 100,
            1
        )
        if resolved_visits > 0
        else None
    )


    # ===================================
    # CANCELLATION RATE
    # ===================================

    cancellation_rate = (
        round(
            cancelled_count / total_bookings * 100,
            1
        )
        if total_bookings > 0
        else None
    )


    # ===================================
    # STATUS DISTRIBUTION
    # ===================================

    status_labels = [
        'Pending',
        'Confirmed',
        'Completed',
        'Cancelled',
        'No Show',
    ]

    status_values = [
        pending_count,
        confirmed_count,
        completed_count,
        cancelled_count,
        no_show_count,
    ]


    # ===================================
    # RETURN ANALYTICS
    # ===================================

    return {

        'selected_year': year,
        'selected_month': month,

        'selected_month_name': calendar.month_name[month],

        'previous_month_name':
            calendar.month_name[previous_month],

        'previous_year': previous_year,

        'current_count': current_count,
        'previous_count': previous_count,

        'monthly_growth': growth,

        'monthly_labels': monthly_labels,
        'monthly_values': monthly_values,

        'weekday_labels': weekday_labels,
        'weekday_values': weekday_values,

        'busiest_day': busiest_day,
        'busiest_day_count': busiest_day_count,

        'hourly_labels': hourly_labels,
        'hourly_values': hourly_values,

        'peak_hour': peak_hour,
        'peak_hour_count': peak_hour_count,

        'average_guests': round(average_guests, 1),

        # RESERVATION PERFORMANCE

        'total_bookings': total_bookings,

        'pending_count': pending_count,
        'confirmed_count': confirmed_count,
        'completed_count': completed_count,
        'cancelled_count': cancelled_count,
        'no_show_count': no_show_count,

        'resolved_visits': resolved_visits,

        'no_show_rate': no_show_rate,
        'attendance_rate': attendance_rate,
        'cancellation_rate': cancellation_rate,

        'status_labels': status_labels,
        'status_values': status_values,

    }
