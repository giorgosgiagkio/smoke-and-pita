from django.db import models

# Create your models here.

from datetime import timedelta

from django.conf import settings
from django.core.validators import MinValueValidator


# ===================================
# TABLE MODEL
# ===================================

class Table(models.Model):

    table_number = models.PositiveIntegerField(
        unique=True,
        validators=[MinValueValidator(1)]
    )

    capacity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['table_number']

    def __str__(self):
        return f"Table {self.table_number} ({self.capacity} guests)"


# ===================================
# RESERVATION MODEL
# ===================================

class Reservation(models.Model):

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('no_show', 'No Show'),
    ]

    table = models.ForeignKey(
        Table,
        on_delete=models.PROTECT,
        related_name='reservations'
    )

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reservations'
    )

    full_name = models.CharField(max_length=150)

    email = models.EmailField()

    phone = models.CharField(max_length=20)

    start_time = models.DateTimeField()

    end_time = models.DateTimeField(editable=False)

    number_of_guests = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    special_requests = models.TextField(
        blank=True,
        max_length=1000
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:

        ordering = ['-start_time']

        indexes = [
            models.Index(
                fields=['table', 'start_time', 'end_time']
            ),
        ]

    def save(self, *args, **kwargs):

        self.end_time = self.start_time + timedelta(minutes=90)

        if kwargs.get('update_fields') is not None:
            kwargs['update_fields'] = set(
                kwargs['update_fields']
            ) | {'end_time'}

        super().save(*args, **kwargs)

    def __str__(self):

        return f"Reservation #{self.pk} - {self.full_name}"
