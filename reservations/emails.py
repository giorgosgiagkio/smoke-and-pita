import logging
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from django.core.mail import EmailMessage
from django.utils import timezone


logger = logging.getLogger(__name__)


# ===================================
# RESERVATION EMAIL NOTIFICATIONS
# ===================================

def send_reservation_emails(reservation):

    start = timezone.localtime(reservation.start_time)
    end = timezone.localtime(reservation.end_time)

    reservation_date = start.strftime('%d/%m/%Y')
    start_time = start.strftime('%H:%M')
    end_time = end.strftime('%H:%M')

    # ===================================
    # EMAIL TO RESTAURANT
    # ===================================

    restaurant_subject = (
        f'SMOKE & PITA - New Reservation #{reservation.id}'
    )

    restaurant_body = (
        "A new reservation has been received.\n\n"
        f"Reservation ID: {reservation.id}\n"
        f"Customer: {reservation.full_name}\n"
        f"Email: {reservation.email}\n"
        f"Phone: {reservation.phone}\n"
        f"Date: {reservation_date}\n"
        f"Time: {start_time} - {end_time}\n"
        f"Guests: {reservation.number_of_guests}\n"
        f"Table: {reservation.table.table_number}\n"
        f"Status: {reservation.get_status_display()}\n\n"
        f"Special Requests:\n"
        f"{reservation.special_requests or 'None'}\n\n"
        "SMOKE & PITA - Reservation System"
    )

    restaurant_email = EmailMessage(
        subject=restaurant_subject,
        body=restaurant_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[settings.CONTACT_EMAIL],
        reply_to=[reservation.email],
    )

    # ===================================
    # EMAIL TO CUSTOMER
    # ===================================

    customer_subject = (
        f'SMOKE & PITA - Reservation Received #{reservation.id}'
    )

    customer_body = (
        f"Hello {reservation.full_name},\n\n"
        "Thank you for choosing SMOKE & PITA!\n\n"
        "We have received your reservation request.\n\n"
        f"Reservation ID: {reservation.id}\n"
        f"Date: {reservation_date}\n"
        f"Time: {start_time} - {end_time}\n"
        f"Guests: {reservation.number_of_guests}\n\n"
        "Your reservation is pending confirmation.\n\n"
        "We look forward to welcoming you!\n\n"
        "SMOKE & PITA\n"
        "Authentic Greek Street Food"
    )


    customer_html = render_to_string(
        'reservations/emails/customer_confirmation.html',
        {
            'reservation': reservation,
            'reservation_date': reservation_date,
            'start_time': start_time,
            'end_time': end_time,
        }
    )

    customer_email = EmailMultiAlternatives(
        subject=customer_subject,
        body=customer_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[reservation.email],
        reply_to=[settings.CONTACT_EMAIL],
    )

    customer_email.attach_alternative(
        customer_html,
        'text/html'
    )


    # ===================================
    # SEND EMAILS
    # ===================================

    for email in (restaurant_email, customer_email):

        try:

            email.send(fail_silently=False)

        except Exception:

            logger.exception(
                "Failed to send reservation email for reservation %s",
                reservation.id
            )

# ===================================
# RESERVATION CANCELLATION EMAILS
# ===================================

def send_cancellation_emails(reservation):

    try:

        start = timezone.localtime(reservation.start_time)
        end = timezone.localtime(reservation.end_time)

        reservation_date = start.strftime('%d/%m/%Y')
        start_time = start.strftime('%H:%M')
        end_time = end.strftime('%H:%M')

    except Exception:

        logger.exception(
            "Failed to prepare cancellation email for reservation %s",
            reservation.id
        )

        return


    # ===================================
    # EMAIL TO RESTAURANT
    # ===================================

    try:

        restaurant_email = EmailMessage(

            subject=(
                f'SMOKE & PITA - Cancelled Reservation #{reservation.id}'
            ),

            body=(
                "A reservation has been cancelled.\n\n"
                f"Reservation ID: {reservation.id}\n"
                f"Customer: {reservation.full_name}\n"
                f"Date: {reservation_date}\n"
                f"Time: {start_time} - {end_time}\n"
                f"Guests: {reservation.number_of_guests}\n"
                f"Table: {reservation.table.table_number}\n"
                "Status: Cancelled\n\n"
                "SMOKE & PITA - Reservation System"
            ),

            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[settings.CONTACT_EMAIL],

        )

        restaurant_email.send(fail_silently=False)

    except Exception:

        logger.exception(
            "Failed to send restaurant cancellation email for reservation %s",
            reservation.id
        )


    # ===================================
    # EMAIL TO CUSTOMER
    # ===================================

    try:

        customer_body = (
            f"Hello {reservation.full_name},\n\n"
            "Your reservation has been successfully cancelled.\n\n"
            f"Reservation ID: {reservation.id}\n"
            f"Date: {reservation_date}\n"
            f"Time: {start_time} - {end_time}\n"
            f"Guests: {reservation.number_of_guests}\n\n"
            "We hope to welcome you again soon!\n\n"
            "SMOKE & PITA"
        )

        customer_html = render_to_string(
            'reservations/emails/customer_cancellation.html',
            {
                'reservation': reservation,
                'reservation_date': reservation_date,
                'start_time': start_time,
                'end_time': end_time,
            }
        )

        customer_email = EmailMultiAlternatives(

            subject=(
                f'SMOKE & PITA - Reservation Cancelled #{reservation.id}'
            ),

            body=customer_body,

            from_email=settings.DEFAULT_FROM_EMAIL,

            to=[reservation.email],

            reply_to=[settings.CONTACT_EMAIL],

        )

        customer_email.attach_alternative(
            customer_html,
            'text/html'
        )

        customer_email.send(fail_silently=False)

    except Exception:

        logger.exception(
            "Failed to send customer cancellation email for reservation %s",
            reservation.id
        )




# ===================================
# RESERVATION CONFIRMATION EMAIL
# ===================================

def send_confirmation_email(reservation):

    try:

        start = timezone.localtime(
            reservation.start_time
        )

        end = timezone.localtime(
            reservation.end_time
        )

        reservation_date = start.strftime('%d/%m/%Y')
        start_time = start.strftime('%H:%M')
        end_time = end.strftime('%H:%M')

        customer_body = (
            f"Hello {reservation.full_name},\n\n"
            "Great news! Your reservation at "
            "SMOKE & PITA has been confirmed.\n\n"
            f"Reservation ID: {reservation.id}\n"
            f"Date: {reservation_date}\n"
            f"Time: {start_time} - {end_time}\n"
            f"Guests: {reservation.number_of_guests}\n"
            "Status: Confirmed\n\n"
            "We look forward to welcoming you!\n\n"
            "SMOKE & PITA\n"
            "Authentic Greek Street Food"
        )

        customer_email = EmailMultiAlternatives(

            subject=(
                f'SMOKE & PITA - Reservation Confirmed '
                f'#{reservation.id}'
            ),

            body=customer_body,

            from_email=settings.DEFAULT_FROM_EMAIL,

            to=[reservation.email],

            reply_to=[settings.CONTACT_EMAIL],

        )

        try:

            customer_html = render_to_string(
                'reservations/emails/customer_confirmed.html',
                {
                    'reservation': reservation,
                    'reservation_date': reservation_date,
                    'start_time': start_time,
                    'end_time': end_time,
                }
            )

            customer_email.attach_alternative(
                customer_html,
                'text/html'
            )

        except Exception:

            logger.exception(
                "Failed to render confirmation email for reservation %s",
                reservation.id
            )

        customer_email.send(fail_silently=False)

    except Exception:

        logger.exception(
            "Failed to send confirmation email for reservation %s",
            reservation.id
        )

