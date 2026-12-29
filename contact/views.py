
import logging

from django.shortcuts import render
from django.core.mail import EmailMessage
from django.conf import settings

from rest_framework import generics
from rest_framework.permissions import AllowAny

from .models import ContactMessage
from .serializers import ContactMessageSerializer
from .throttles import ContactMessageThrottle


logger = logging.getLogger(__name__)


# CONTACT PAGE

def contact(request):
    return render(request, 'contact/contact.html')


# CONTACT MESSAGE API

class ContactMessageCreateAPIView(generics.CreateAPIView):

    queryset = ContactMessage.objects.all()
    serializer_class = ContactMessageSerializer
    permission_classes = [AllowAny]
    throttle_classes = [ContactMessageThrottle]


    def perform_create(self, serializer):

        # Save message to database
        contact_message = serializer.save()

        # Email subject
        subject = 'SMOKE & PITA - New Contact Message'

        # Email content
        body = (
            "You have received a new contact message.\n\n"
            f"Name: {contact_message.full_name}\n"
            f"Email: {contact_message.email}\n"
            f"Subject: {contact_message.subject}\n\n"
            f"Message:\n{contact_message.message}\n\n"
            "----------------------------------------\n"
            "Sent from SMOKE & PITA Contact Form."
        )

        # Create email
        email = EmailMessage(
            subject=subject,
            body=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[settings.CONTACT_EMAIL],
            reply_to=[contact_message.email],
        )

        # Send email
        try:
            email.send(fail_silently=False)

        except Exception:
            logger.exception(
                "Failed to send contact email for message ID %s",
                contact_message.pk
            )
