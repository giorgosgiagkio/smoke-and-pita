from products.models import Product
from .services import (
    get_product_dashboard_statistics,
    create_product,
    update_product,
    prepare_product_translations,
)
from .forms import ProductForm
from django.views.decorators.http import require_http_methods

from django.contrib import messages
from django.utils.translation import gettext as _
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST
from django.core.exceptions import ValidationError

from orders.services import update_order_status
from django.db.models import Q
from django.core.paginator import Paginator
from django.utils.dateparse import parse_date

from orders.models import Order
from orders.services import get_available_order_actions

from .services import get_order_dashboard_statistics
from .forms import TableScheduleForm

from .services import get_table_schedule
from datetime import datetime

from .forms import TableAvailabilityForm

from .services import get_table_availability

from reservations.services import OPENING_TIME
from .forms import TableForm

from .services import (
    create_table,
    update_table,
    set_table_active,
)
import calendar
from datetime import timedelta
from django.shortcuts import render
from django.utils import timezone
from django.db.models import Count, Sum, Q
from django.db.models.functions import TruncDate, TruncMonth
from django.core.paginator import Paginator
from django.utils.dateparse import parse_date
from reservations.models import Reservation, Table
from .analytics import get_reservation_analytics
from .permissions import owner_required
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST
from django.core.exceptions import ValidationError
from django.contrib import messages
from django.db import transaction

from reservations.services import (
    confirm_reservation,
    cancel_reservation,
    complete_reservation,
    mark_reservation_no_show,
)

from reservations.emails import (
    send_confirmation_email,
    send_cancellation_emails,
)


# ===================================
# DASHBOARD OVERVIEW
# ===================================

@owner_required
def overview(request):

    today = timezone.localdate()

    current_year = today.year
    current_month = today.month
    # ===================================
    # ANALYTICS FILTERS
    # ===================================

    try:
        selected_year = int(
            request.GET.get('year', current_year)
        )

        selected_month = int(
            request.GET.get('month', current_month)
        )

    except (ValueError, TypeError):

        selected_year = current_year
        selected_month = current_month


    if not 2000 <= selected_year <= current_year + 1:
        selected_year = current_year

    if not 1 <= selected_month <= 12:
        selected_month = current_month


    analytics = get_reservation_analytics(
        selected_year,
        selected_month
    )

    available_years = list(
        range(current_year + 1, 1999, -1)
    )

    available_months = [
        (month, calendar.month_name[month])
        for month in range(1, 13)
    ]


    # ===================================
    # ACTIVE AND COMPLETED RESERVATIONS
    # ===================================

    reservations = Reservation.objects.filter(
        status__in=['confirmed', 'completed']
    )


    # ===================================
    # TODAY'S STATISTICS
    # ===================================

    today_reservations = reservations.filter(
        start_time__date=today
    )

    today_count = today_reservations.count()

    today_guests = today_reservations.aggregate(
        total=Sum('number_of_guests')
    )['total'] or 0


    # ===================================
    # MONTHLY STATISTICS
    # ===================================

    monthly_count = reservations.filter(
        start_time__year=current_year,
        start_time__month=current_month
    ).count()


    # ===================================
    # YEARLY STATISTICS
    # ===================================

    yearly_count = reservations.filter(
        start_time__year=current_year
    ).count()


    # ===================================
    # TOTAL STATISTICS
    # ===================================

    total_count = reservations.count()

    pending_count = Reservation.objects.filter(
        status='pending',
        start_time__gt=timezone.now()
    ).count()


    # ===================================
    # LAST 7 DAYS
    # ===================================

    week_start = today - timedelta(days=6)

    daily_results = (
        reservations.filter(
            start_time__date__range=(week_start, today)
        )
        .annotate(day=TruncDate('start_time'))
        .values('day')
        .annotate(total=Count('id'))
        .order_by('day')
    )

    daily_lookup = {
        item['day']: item['total']
        for item in daily_results
    }

    daily_labels = []
    daily_values = []

    for i in range(7):

        day = week_start + timedelta(days=i)

        daily_labels.append(
            day.strftime('%d/%m')
        )

        daily_values.append(
            daily_lookup.get(day, 0)
        )

    weekly_count = sum(daily_values)


    # ===================================
    # MONTHLY COMPARISON
    # ===================================

    monthly_results = (
        reservations.filter(
            start_time__year=current_year
        )
        .annotate(month=TruncMonth('start_time'))
        .values('month')
        .annotate(total=Count('id'))
        .order_by('month')
    )

    monthly_lookup = {
        item['month'].month: item['total']
        for item in monthly_results
    }

    monthly_labels = [
        calendar.month_abbr[month]
        for month in range(1, 13)
    ]

    monthly_values = [
        monthly_lookup.get(month, 0)
        for month in range(1, 13)
    ]


    # ===================================
    # BUSIEST MONTH
    # ===================================

    busiest_month = None
    busiest_month_count = max(monthly_values)

    if busiest_month_count > 0:

        busiest_month = ', '.join(
            calendar.month_name[index + 1]
            for index, value in enumerate(monthly_values)
            if value == busiest_month_count
        )


    # ===================================
    # RESERVATION STATUS STATISTICS
    # ===================================

    status_choices = Reservation.STATUS_CHOICES
    status_labels = [label for code, label in status_choices]

    status_results = (
        Reservation.objects
        .values('status')
        .annotate(total=Count('id'))
    )

    status_lookup = {
        item['status']: item['total']
        for item in status_results
    }

    status_values = [
        status_lookup.get(code, 0)
        for code, label in status_choices
    ]

    all_reservations_count = sum(status_lookup.values())
    cancelled_count = status_lookup.get('cancelled', 0)

    cancellation_rate = (
        round(cancelled_count / all_reservations_count * 100, 1)
        if all_reservations_count > 0
        else 0
    )


    # ===================================
    # RECENT RESERVATIONS
    # ===================================

    recent_reservations = (
        Reservation.objects
        .select_related('table')
        .order_by('-created_at')[:5]
    )


    # ===================================
    # TEMPLATE CONTEXT
    # ===================================

    context = {

        'today_count': today_count,
        'today_guests': today_guests,

        'weekly_count': weekly_count,
        'monthly_count': monthly_count,
        'yearly_count': yearly_count,
        'total_count': total_count,

        'pending_count': pending_count,

        'current_year': current_year,

        'busiest_month': busiest_month,
        'busiest_month_count': busiest_month_count,

        'cancellation_rate': cancellation_rate,

        'daily_labels': daily_labels,
        'daily_values': daily_values,

        'monthly_labels': monthly_labels,
        'monthly_values': monthly_values,

        'status_labels': status_labels,
        'status_values': status_values,

        'recent_reservations': recent_reservations,

    }

    context['analytics'] = analytics
    context['available_years'] = available_years
    context['available_months'] = available_months
    selected_monthly_values = analytics['monthly_values']

    maximum = max(selected_monthly_values)

    context['busiest_month_count'] = maximum

    context['busiest_month'] = (
        ', '.join(
            calendar.month_name[index + 1]
            for index, value in enumerate(selected_monthly_values)
            if value == maximum
        )
        if maximum > 0
        else None
    )

    return render(
        request,
        'dashboard/overview.html',
        context
    )



# ===================================
# RESERVATION MANAGEMENT
# ===================================

@owner_required
def reservation_list(request):

    today = timezone.localdate()

    now = timezone.now()

    no_show_cutoff = now - timedelta(minutes=15)

    all_reservations = Reservation.objects.all()


    # ===================================
    # STATISTICS
    # ===================================

    today_reservations = all_reservations.filter(
        start_time__date=today,
        status__in=[
            'pending',
            'confirmed',
            'completed'
        ]
    )

    today_count = today_reservations.count()

    today_guests = today_reservations.aggregate(
        total=Sum('number_of_guests')
    )['total'] or 0

    pending_count = all_reservations.filter(
        status='pending'
    ).count()

    confirmed_count = all_reservations.filter(
        status='confirmed',
        start_time__date=today
    ).count()


    # ===================================
    # RESERVATION QUERYSET
    # ===================================

    reservations = all_reservations.select_related(
        'table',
        'customer'
    ).order_by('-start_time', '-id')


    # ===================================
    # GET FILTERS
    # ===================================

    selected_status = request.GET.get(
        'status', ''
    )

    selected_date = request.GET.get(
        'date', ''
    )

    search_query = request.GET.get(
        'search', ''
    ).strip()


    # ===================================
    # STATUS FILTER
    # ===================================

    valid_statuses = [
        'pending',
        'confirmed',
        'completed',
        'cancelled',
        'no_show',
    ]

    if selected_status in valid_statuses:

        reservations = reservations.filter(
            status=selected_status
        )

    else:

        selected_status = ''


    # ===================================
    # DATE FILTER
    # ===================================

    if selected_date:

        try:
            parsed_date = parse_date(selected_date)

        except ValueError:
            parsed_date = None

        if parsed_date:

            reservations = reservations.filter(
                start_time__date=parsed_date
            )

        else:

            selected_date = ''


    # ===================================
    # SEARCH FILTER
    # ===================================

    if search_query:

        reservations = reservations.filter(

            Q(full_name__icontains=search_query) |

            Q(email__icontains=search_query) |

            Q(phone__icontains=search_query)

        )


    # ===================================
    # PAGINATION
    # ===================================

    paginator = Paginator(reservations, 15)

    page_number = request.GET.get('page')

    page_obj = paginator.get_page(page_number)


    # ===================================
    # CONTEXT
    # ===================================

    context = {

        'today_count': today_count,
        'today_guests': today_guests,

        'pending_count': pending_count,
        'confirmed_count': confirmed_count,

        'page_obj': page_obj,

        'selected_status': selected_status,
        'selected_date': selected_date,
        'search_query': search_query,

        'now': now,
        'no_show_cutoff': no_show_cutoff,

    }

    return render(
        request,
        'dashboard/reservations.html',
        context
    )




# ===================================
# RESERVATION ACTIONS
# ===================================

@owner_required
@require_POST
def reservation_action(request, reservation_id):

    get_object_or_404(
        Reservation,
        id=reservation_id
    )

    action = request.POST.get('action')

    try:

        with transaction.atomic():

            # CONFIRM RESERVATION

            if action == 'confirm':

                reservation = confirm_reservation(
                    reservation_id
                )

                transaction.on_commit(
                    lambda: send_confirmation_email(reservation),
                    robust=True
                )

                success_message = (
                    f'Reservation #{reservation.id} '
                    'has been confirmed.'
                )


            # CANCEL RESERVATION

            elif action == 'cancel':

                reservation = cancel_reservation(
                    reservation_id
                )

                transaction.on_commit(
                    lambda: send_cancellation_emails(reservation),
                    robust=True
                )

                success_message = (
                    f'Reservation #{reservation.id} '
                    'has been cancelled.'
                )


            # COMPLETE RESERVATION

            elif action == 'complete':

                reservation = complete_reservation(
                    reservation_id
                )

                success_message = (
                    f'Reservation #{reservation.id} '
                    'has been completed.'
                )


            # MARK AS NO SHOW

            elif action == 'no_show':

                reservation = mark_reservation_no_show(
                    reservation_id
                )

                success_message = (
                    f'Reservation #{reservation.id} '
                    'has been marked as No Show.'
                )


            # INVALID ACTION

            else:

                raise ValidationError(
                    'Invalid reservation action.'
                )

        messages.success(
            request,
            success_message
        )

    except ValidationError as error:

        messages.error(
            request,
            ' '.join(error.messages)
        )

    return redirect('dashboard:reservations')


# ===================================
# TABLE MANAGEMENT
# ===================================

@owner_required
def table_list(request):

    tables = Table.objects.all().order_by(
        'table_number'
    )

    # ===================================
    # TABLE STATISTICS
    # ===================================

    statistics = tables.aggregate(

        total_tables=Count('id'),

        active_tables=Count(
            'id',
            filter=Q(is_active=True)
        ),

        inactive_tables=Count(
            'id',
            filter=Q(is_active=False)
        ),

        total_capacity=Sum('capacity'),

        active_capacity=Sum(
            'capacity',
            filter=Q(is_active=True)
        ),

    )


    # ===================================
    # CAPACITY DISTRIBUTION
    # ===================================

    capacity_distribution = (
        tables
        .values('capacity')
        .annotate(total=Count('id'))
        .order_by('capacity')
    )


    # ===================================
    # TEMPLATE CONTEXT
    # ===================================

    context = {

        'tables': tables,

        'total_tables':
            statistics['total_tables'],

        'active_tables':
            statistics['active_tables'],

        'inactive_tables':
            statistics['inactive_tables'],

        'total_capacity':
            statistics['total_capacity'] or 0,

        'active_capacity':
            statistics['active_capacity'] or 0,

        'capacity_distribution':
            capacity_distribution,

    }

    return render(
        request,
        'dashboard/tables.html',
        context
    )

# ===================================
# ADD TABLE
# ===================================

@owner_required
def table_create(request):

    if request.method == 'POST':

        form = TableForm(request.POST)

        if form.is_valid():

            try:

                table = create_table(
                    **form.cleaned_data
                )

                messages.success(
                    request,
                    f'Table {table.table_number} '
                    f'has been created successfully.'
                )

                return redirect('dashboard:tables')

            except ValidationError as error:

                form.add_error(
                    None,
                    ' '.join(error.messages)
                )

    else:

        form = TableForm()

    context = {

        'form': form,

        'page_title': 'Add New Table',

        'page_description':
            'Register a new restaurant table.',

        'submit_label': 'Create Table',

        'is_edit': False,

    }

    return render(
        request,
        'dashboard/table_form.html',
        context
    )


# ===================================
# EDIT TABLE
# ===================================

@owner_required
def table_edit(request, table_id):

    table = get_object_or_404(
        Table,
        id=table_id
    )

    if request.method == 'POST':

        form = TableForm(
            request.POST,
            instance=table
        )

        if form.is_valid():

            try:

                updated_table = update_table(
                    table_id=table_id,
                    **form.cleaned_data
                )

                messages.success(
                    request,
                    f'Table {updated_table.table_number} '
                    f'has been updated successfully.'
                )

                return redirect('dashboard:tables')

            except ValidationError as error:

                form.add_error(
                    None,
                    ' '.join(error.messages)
                )

    else:

        form = TableForm(
            instance=table
        )

    context = {

        'form': form,

        'table': table,

        'page_title': 'Edit Table',

        'page_description':
            'Update your restaurant table details.',

        'submit_label': _('Save Changes'),

        'is_edit': True,

    }

    return render(
        request,
        'dashboard/table_form.html',
        context
    )


# ===================================
# ACTIVATE / DEACTIVATE TABLE
# ===================================

@owner_required
@require_POST
def table_action(request, table_id):

    get_object_or_404(
        Table,
        id=table_id
    )

    action = request.POST.get('action')

    try:

        if action == 'activate':

            table = set_table_active(
                table_id=table_id,
                is_active=True
            )

            messages.success(
                request,
                f'Table {table.table_number} '
                f'has been activated.'
            )

        elif action == 'deactivate':

            table = set_table_active(
                table_id=table_id,
                is_active=False
            )

            messages.success(
                request,
                f'Table {table.table_number} '
                f'has been deactivated.'
            )

        else:

            raise ValidationError(
                'Invalid table action.'
            )

    except ValidationError as error:

        messages.error(
            request,
            ' '.join(error.messages)
        )

    return redirect('dashboard:tables')

# ===================================
# TABLE AVAILABILITY VIEW
# ===================================

@owner_required
def table_availability(request):

    today = timezone.localdate()

    # ===================================
    # DEFAULT FILTER VALUES
    # ===================================

    default_date = today

    default_time = OPENING_TIME.strftime('%H:%M')

    # ===================================
    # INITIALIZE FORM
    # ===================================

    if request.GET:

        form = TableAvailabilityForm(
            request.GET
        )

    else:

        form = TableAvailabilityForm({
            'date': default_date,
            'time': default_time,
        })


    availability = None

    # ===================================
    # CALCULATE AVAILABILITY
    # ===================================

    if form.is_valid():

        start_time = form.cleaned_data['start_time']

        availability = get_table_availability(
            start_time
        )


    # ===================================
    # TEMPLATE CONTEXT
    # ===================================

    context = {

        'form': form,

        'availability': availability,

    }

    return render(
        request,
        'dashboard/table_availability.html',
        context
    )

# ===================================
# TABLE RESERVATION SCHEDULE
# ===================================

@owner_required
def table_schedule(request, table_id):

    table = get_object_or_404(
        Table,
        id=table_id
    )

    today = timezone.localdate()


    # ===================================
    # DATE FILTER
    # ===================================

    if request.GET:

        form = TableScheduleForm(
            request.GET
        )

    else:

        form = TableScheduleForm({

            'date': today,

        })


    schedule = None


    # ===================================
    # GET TABLE SCHEDULE
    # ===================================

    if form.is_valid():

        selected_date = form.cleaned_data['date']

        schedule = get_table_schedule(

            table_id=table.id,

            selected_date=selected_date

        )


    # ===================================
    # TEMPLATE CONTEXT
    # ===================================

    context = {

        'table': table,

        'form': form,

        'schedule': schedule,

    }

    return render(

        request,

        'dashboard/table_schedule.html',

        context

    )

# ===================================
# ORDER MANAGEMENT DASHBOARD
# ===================================

@owner_required
def order_list(request):

    statistics = get_order_dashboard_statistics()

    orders = Order.objects.select_related(
        'customer'
    ).prefetch_related(
        'items__product'
    ).order_by(
        '-created_at',
        '-id'
    )

    # ===================================
    # FILTER PARAMETERS
    # ===================================

    selected_status = request.GET.get(
        'status', ''
    )

    selected_date = request.GET.get(
        'date', ''
    )

    search_query = request.GET.get(
        'search', ''
    ).strip()

    customer_type = request.GET.get(
        'customer_type', ''
    )

    # ===================================
    # STATUS FILTER
    # ===================================

    valid_statuses = dict(Order.STATUS_CHOICES)

    if selected_status in valid_statuses:

        orders = orders.filter(
            status=selected_status
        )

    else:

        selected_status = ''

    # ===================================
    # DATE FILTER
    # ===================================

    if selected_date:

        try:
            parsed_date = parse_date(selected_date)

        except ValueError:
            parsed_date = None

        if parsed_date:

            orders = orders.filter(
                created_at__date=parsed_date
            )

        else:

            selected_date = ''

    # ===================================
    # CUSTOMER TYPE FILTER
    # ===================================

    if customer_type == 'guest':

        orders = orders.filter(
            customer__isnull=True
        )

    elif customer_type == 'registered':

        orders = orders.filter(
            customer__isnull=False
        )

    else:

        customer_type = ''

    # ===================================
    # SEARCH
    # ===================================

    if search_query:

        search_filter = (

            Q(customer_name__icontains=search_query)
            | Q(customer_email__icontains=search_query)
            | Q(customer_phone__icontains=search_query)
            | Q(customer_address__icontains=search_query)
            | Q(customer__username__icontains=search_query)

        )

        order_number = search_query.lstrip('#')

        if (
            order_number.isascii()
            and order_number.isdigit()
            and len(order_number) <= 18
        ):

            search_filter |= Q(
                id=int(order_number)
            )

        orders = orders.filter(search_filter)

    # ===================================
    # PAGINATION
    # ===================================

    paginator = Paginator(orders, 15)

    page_number = request.GET.get('page')

    page_obj = paginator.get_page(page_number)

    # ===================================
    # AVAILABLE ORDER ACTIONS
    # ===================================

    for order in page_obj:

        order.available_actions = (
            get_available_order_actions(order)
        )

    # Preserve filters during pagination

    filter_params = request.GET.copy()
    filter_params.pop('page', None)

    context = {

        'statistics': statistics,

        'orders': page_obj,

        'page_obj': page_obj,

        'status_choices': Order.STATUS_CHOICES,

        'selected_status': selected_status,

        'selected_date': selected_date,

        'search_query': search_query,

        'customer_type': customer_type,

        'filtered_count': paginator.count,

        'filter_query': filter_params.urlencode(),

    }

    return render(
        request,
        'dashboard/orders.html',
        context
    )

# ===================================
# ORDER STATUS ACTIONS
# ===================================

@owner_required
@require_POST
def order_action(request, order_id):

    order = get_object_or_404(
        Order,
        id=order_id
    )

    new_status = request.POST.get('status', '')

    try:

        order = update_order_status(
            order_id=order.id,
            new_status=new_status
        )

        messages.success(
            request,
            f'Order #{order.id} successfully updated '
            f'to {order.get_status_display()}.'
        )

    except ValidationError as error:

        messages.error(
            request,
            ' '.join(error.messages)
        )

    if request.POST.get('return_to') == 'detail':

        return redirect(
            'dashboard:order-detail',
            order_id=order_id
        )

    return redirect('dashboard:orders')

# ===================================
# ORDER DETAILS
# ===================================

@owner_required
def order_detail(request, order_id):

    order = get_object_or_404(

        Order.objects.select_related(
            'customer'
        ).prefetch_related(
            'items__product'
        ),

        id=order_id

    )

    available_actions = get_available_order_actions(
        order
    )

    total_quantity = sum(
        item.quantity
        for item in order.items.all()
    )

    context = {

        'order': order,

        'available_actions': available_actions,

        'total_quantity': total_quantity,

    }

    return render(
        request,
        'dashboard/order_detail.html',
        context
    )


# ===================================
# PRODUCT MANAGEMENT DASHBOARD
# ===================================

@owner_required
def product_list(request):

    statistics = get_product_dashboard_statistics()
    products = Product.objects.all().order_by('category', 'name', 'id')

    search_query = request.GET.get('search', '').strip()
    selected_category = request.GET.get('category', '')
    selected_availability = request.GET.get('availability', '')
    selected_offer = request.GET.get('offer', '')

    # Category filter
    if selected_category in dict(Product.CATEGORY_CHOICES):
        products = products.filter(category=selected_category)
    else:
        selected_category = ''

    # Availability filter
    if selected_availability == 'available':
        products = products.filter(available=True)
    elif selected_availability == 'unavailable':
        products = products.filter(available=False)
    else:
        selected_availability = ''

    # Offer filter
    if selected_offer == 'on_offer':
        products = products.filter(is_on_offer=True)
    elif selected_offer == 'regular':
        products = products.filter(is_on_offer=False)
    else:
        selected_offer = ''

    # Search by name, description or product ID
    if search_query:
        search_filter = (
            Q(name__icontains=search_query)
            | Q(description__icontains=search_query)
        )

        product_number = search_query.lstrip('#')
        if (
            product_number.isascii()
            and product_number.isdigit()
            and len(product_number) <= 18
        ):
            search_filter |= Q(id=int(product_number))

        products = products.filter(search_filter)

    # Pagination
    paginator = Paginator(products, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    filter_params = request.GET.copy()
    filter_params.pop('page', None)

    context = {
        'statistics': statistics,
        'products': page_obj,
        'page_obj': page_obj,
        'category_choices': Product.CATEGORY_CHOICES,
        'search_query': search_query,
        'selected_category': selected_category,
        'selected_availability': selected_availability,
        'selected_offer': selected_offer,
        'filtered_count': paginator.count,
        'filter_query': filter_params.urlencode(),
    }

    return render(request, 'dashboard/products.html', context)


# ===================================
# CREATE PRODUCT
# ===================================

@owner_required
@require_http_methods(["GET", "POST"])
def product_create(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)

        if form.is_valid():
            try:
                data, source_language, manual = form.get_translation_input(creating=True)
                data, missing = prepare_product_translations(
                    data,
                    source_language=source_language,
                    manual_translations=manual,
                    source_values=form.cleaned_data,
                )
                product = create_product(**data)
            except ValidationError as error:
                form.add_error(None, ' '.join(error.messages))
            else:
                messages.success(
                    request,
                    _('Product #%(id)s (%(name)s) has been created successfully.') % {
                        'id': product.id, 'name': product.name,
                    }
                )
                if missing:
                    messages.warning(
                        request,
                        _('Some translations could not be generated. The original text was saved.')
                    )
                return redirect('dashboard:products')
    else:
        form = ProductForm()

    context = {
        'form': form,
        'page_title': _('Add New Product'),
        'page_description': _('Create a new product for your restaurant menu.'),
        'submit_label': _('Create Product'),
        'is_edit': False,
    }
    return render(request, 'dashboard/product_form.html', context)


# ===================================
# EDIT PRODUCT
# ===================================

@owner_required
@require_http_methods(["GET", "POST"])
def product_edit(request, product_id):
    product = get_object_or_404(Product, pk=product_id)

    if request.method == 'POST':
        form = ProductForm(
            request.POST,
            request.FILES,
            instance=product
        )

        if form.is_valid():
            try:
                changes, source_language, manual = form.get_translation_input(creating=False)
                changes, missing = prepare_product_translations(
                    changes,
                    source_language=source_language,
                    manual_translations=manual,
                    source_values=form.cleaned_data,
                )
                updated_product = update_product(
                    product_id=product_id,
                    **changes
                )
            except ValidationError as error:
                form.add_error(None, ' '.join(error.messages))
            else:
                messages.success(
                    request,
                    _('Product #%(id)s (%(name)s) has been updated successfully.') % {
                        'id': updated_product.id, 'name': updated_product.name,
                    }
                )
                if missing:
                    messages.warning(
                        request,
                        _('Some translations could not be generated. The original text was saved.')
                    )
                return redirect('dashboard:products')
    else:
        form = ProductForm(instance=product)

    # ModelForm validation can mutate its instance in memory.
    # Use the saved product for the current image preview.
    product = get_object_or_404(Product, pk=product_id)

    context = {
        'form': form,
        'product': product,
        'page_title': _('Edit Product'),
        'page_description': _('Update your restaurant product details.'),
        'submit_label': 'Save Changes',
        'is_edit': True,
    }
    return render(request, 'dashboard/product_form.html', context)
