from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.core.validators import validate_email

from products.models import Product
from .models import Order, OrderItem
from .emails import (
    ORDER_STATUS_EMAILS,
    send_new_order_notifications,
    send_order_status_notification,
)

# ===================================
# ORDER STATUS CONFIGURATION
# ===================================

ORDER_TRANSITIONS = {
    'pending': ['confirmed', 'cancelled'],
    'confirmed': ['preparing', 'cancelled'],
    'preparing': ['ready', 'cancelled'],
    'ready': ['completed', 'cancelled'],
    'completed': [],
    'cancelled': [],
}


STATUS_TIMESTAMP_FIELDS = {
    'confirmed': 'confirmed_at',
    'preparing': 'preparing_at',
    'ready': 'ready_at',
    'completed': 'completed_at',
    'cancelled': 'cancelled_at',
}


# ===================================
# PRODUCT PRICE
# ===================================

def get_product_price(product):

    if (
        product.is_on_offer
        and product.offer_price is not None
        and Decimal('0.00') <= product.offer_price < product.price
    ):
        return product.offer_price

    return product.price


# ===================================
# CUSTOMER VALIDATION
# ===================================

def validate_customer_details(
    customer_name,
    customer_phone,
    customer_address,
    customer_email
):

    fields = {
        'customer_name': (customer_name, 100),
        'customer_email': (customer_email, 254),
        'customer_phone': (customer_phone, 20),
        'customer_address': (customer_address, 255),
    }

    cleaned_data = {}

    for field, (value, max_length) in fields.items():

        if not isinstance(value, str) or not value.strip():

            raise ValidationError({
                field: 'This field is required.'
            })

        value = value.strip()

        if len(value) > max_length:

            raise ValidationError({
                field: f'Maximum length is {max_length} characters.'
            })

        cleaned_data[field] = value

    # Validate customer email

    try:

        validate_email(
            cleaned_data['customer_email']
        )

    except ValidationError as error:

        raise ValidationError({
            'customer_email': 'Enter a valid email address.'
        }) from error

    return cleaned_data


# ===================================
# CREATE ORDER
# ===================================

@transaction.atomic
def create_order(
    customer_name,
    customer_phone,
    customer_address,
    items,
    customer=None,
    payment_method='cash',
    delivery_time='asap',
    *,
    customer_email
):

    customer_data = validate_customer_details(
        customer_name=customer_name,
        customer_phone=customer_phone,
        customer_address=customer_address,
        customer_email=customer_email
    )

    if payment_method not in dict(Order.PAYMENT_CHOICES):
        raise ValidationError('Invalid payment method.')

    if delivery_time not in dict(Order.DELIVERY_CHOICES):
        raise ValidationError('Invalid delivery time.')

    if not items:
        raise ValidationError('The order cannot be empty.')

    # Combine duplicate products

    quantities = {}

    for item in items:

        raw_quantity = item.get('quantity')
        raw_product_id = item.get('product_id')

        try:

            if isinstance(raw_quantity, bool):
                raise ValueError

            if isinstance(raw_product_id, bool):
                raise ValueError

            quantity = int(str(raw_quantity))
            product_id = int(str(raw_product_id))

        except (ValueError, TypeError):

            raise ValidationError(
                'Invalid product or quantity.'
            )

        if quantity < 1:
            raise ValidationError(
                'Product quantity must be at least 1.'
            )

        if product_id < 1:
            raise ValidationError('Invalid product ID.')

        quantities[product_id] = (
            quantities.get(product_id, 0) + quantity
        )

    # Retrieve products from database

    products = Product.objects.filter(
        id__in=quantities.keys()
    )

    products_by_id = {
        product.id: product
        for product in products
    }

    order_items = []

    total = Decimal('0.00')

    for product_id, quantity in quantities.items():

        product = products_by_id.get(product_id)

        if product is None:
            raise ValidationError(
                'One or more products do not exist.'
            )

        if not product.available:
            raise ValidationError(
                f'{product.name} is not available.'
            )

        unit_price = get_product_price(product)

        order_item = OrderItem(
            product=product,
            quantity=quantity,
            unit_price=unit_price
        )

        order_item.full_clean(exclude=['order'])

        order_items.append(order_item)

        total += unit_price * quantity

    # Create order

    order = Order(
        customer=customer,
        **customer_data,
        payment_method=payment_method,
        delivery_time=delivery_time,
        total_price=total,
        status='pending'
    )

    order.full_clean()
    order.save()

    # Create order items

    for order_item in order_items:
        order_item.order = order

    OrderItem.objects.bulk_create(order_items)

    # Send notifications after successful transaction

    transaction.on_commit(
        lambda order_id=order.id: send_new_order_notifications(
            order_id
        ),
        robust=True
    )

    return order


# ===================================
# AVAILABLE ORDER ACTIONS
# ===================================

def get_available_order_actions(order):

    return ORDER_TRANSITIONS.get(
        order.status,
        []
    ).copy()


# ===================================
# UPDATE ORDER STATUS
# ===================================

@transaction.atomic
def update_order_status(order_id, new_status):

    try:

        order = Order.objects.get(id=order_id)

    except Order.DoesNotExist as error:

        raise ValidationError(
            'Order not found.'
        ) from error

    allowed_statuses = get_available_order_actions(order)

    if new_status not in allowed_statuses:

        raise ValidationError(
            f'Cannot change order status from '
            f'{order.status} to {new_status}.'
        )

    now = timezone.now()

    update_data = {
        'status': new_status,
        'updated_at': now,
    }

    timestamp_field = STATUS_TIMESTAMP_FIELDS.get(
        new_status
    )

    if timestamp_field:

        update_data[timestamp_field] = now

    updated = Order.objects.filter(
        id=order_id,
        status=order.status
    ).update(**update_data)

    if not updated:

        raise ValidationError(
            'The order status has changed. Please try again.'
        )

    order.refresh_from_db()

    # Send status notification after successful transaction

    if new_status in ORDER_STATUS_EMAILS:

        transaction.on_commit(
            lambda order_id=order.id, status=new_status:
                send_order_status_notification(
                    order_id,
                    status
                ),
            robust=True
        )

    return order
