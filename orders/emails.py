
import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

from .models import Order


logger = logging.getLogger(__name__)


# ===================================
# ORDER STATUS EMAIL CONFIGURATION
# ===================================
ORDER_STATUS_EMAILS = {

    'pending': {
        'subject': 'Order Received',
        'template': 'orders/emails/order_received.html',
        'message': (
            'We have received your order and '
            'are waiting for confirmation.'
        ),
    },

    'confirmed': {
        'subject': 'Order Confirmed',
        'template': 'orders/emails/order_confirmed.html',
        'message': (
            'Your order has been accepted '
            'by our restaurant.'
        ),
    },

    'ready': {
        'subject': 'Order Ready',
        'template': 'orders/emails/order_ready.html',
        'message': (
            'Your order is ready for delivery.'
        ),
    },

    'completed': {
        'subject': 'Order Completed',
        'template': 'orders/emails/order_completed.html',
        'message': (
            'Thank you for choosing SMOKE & PITA!'
        ),
    },

    'cancelled': {
        'subject': 'Order Cancelled',
        'template': 'orders/emails/order_cancelled.html',
        'message': (
            'Your order has been cancelled.'
        ),
    },

}


# ===================================
# SEND EMAIL HELPER
# ===================================

def send_order_email(
    subject,
    message,
    recipient,
    template_name,
    context
):

    if not recipient:
        return False

    try:

        html_content = render_to_string(
            template_name,
            context
        )

        email = EmailMultiAlternatives(
            subject=subject,
            body=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient],
        )

        email.attach_alternative(
            html_content,
            'text/html'
        )

        return email.send(
            fail_silently=False
        ) == 1

    except Exception:

        logger.exception(
            'Failed to send order email: %s',
            subject
        )

        return False


# ===================================
# CUSTOMER ORDER EMAIL
# ===================================

def send_customer_order_email(order, status):

    if not order.customer_email:
        return False

    configuration = ORDER_STATUS_EMAILS.get(
        status
    )

    if configuration is None:
        return False

    subject = (
        f"SMOKE & PITA | "
        f"{configuration['subject']} "
        f"#{order.id}"
    )

    message = (
        f"Hello {order.customer_name},\n\n"
        f"{configuration['message']}\n\n"
        f"Order Number: #{order.id}\n"
        f"Total: {order.total_price:.2f} EUR\n\n"
        f"SMOKE & PITA"
    )

    context = {
        'order': order,
        'items': order.items.all(),
        'status': status,
        'message': configuration['message'],
    }

    return send_order_email(
        subject=subject,
        message=message,
        recipient=order.customer_email,
        template_name=configuration['template'],
        context=context
    )


# ===================================
# RESTAURANT NEW ORDER EMAIL
# ===================================

def send_restaurant_order_email(order):

    subject = (
        f'SMOKE & PITA | New Order #{order.id}'
    )

    message = (
        f'A new order has been received.\n\n'
        f'Order Number: #{order.id}\n'
        f'Customer: {order.customer_name}\n'
        f'Email: {order.customer_email}\n'
        f'Phone: {order.customer_phone}\n'
        f'Address: {order.customer_address}\n'
        f'Total: {order.total_price:.2f} EUR\n'
        f'Payment: {order.get_payment_method_display()}'
    )

    context = {
        'order': order,
        'items': order.items.all(),
    }

    return send_order_email(
        subject=subject,
        message=message,
        recipient=settings.CONTACT_EMAIL,
        template_name='orders/emails/new_order.html',
        context=context
    )


# ===================================
# NEW ORDER NOTIFICATIONS
# ===================================

def send_new_order_notifications(order_id):

    order = Order.objects.prefetch_related(
        'items__product'
    ).get(id=order_id)

    customer_sent = send_customer_order_email(
        order,
        'pending'
    )

    restaurant_sent = send_restaurant_order_email(
        order
    )

    return {
        'customer_sent': customer_sent,
        'restaurant_sent': restaurant_sent,
    }


# ===================================
# ORDER STATUS NOTIFICATION
# ===================================

def send_order_status_notification(
    order_id,
    status
):

    if status not in ORDER_STATUS_EMAILS:
        return False

    order = Order.objects.prefetch_related(
        'items__product'
    ).get(id=order_id)

    return send_customer_order_email(
        order,
        status
    )
