
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator

from products.models import Product


# ===================================
# ORDER MODEL
# ===================================

class Order(models.Model):

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('preparing', 'Preparing'),
        ('ready', 'Ready'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    PAYMENT_CHOICES = [
        ('cash', 'Cash to the courier'),
    ]

    DELIVERY_CHOICES = [
        ('asap', 'As soon as possible'),
    ]


    # ===================================
    # CUSTOMER INFORMATION
    # ===================================

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    customer_name = models.CharField(
        max_length=100,
        default=''
    )
    
    customer_email = models.EmailField(
    max_length=254,
    blank=True,
    default=''
    )

    customer_phone = models.CharField(
        max_length=20,
        default=''
    )

    customer_address = models.CharField(
        max_length=255,
        default=''
    )


    # ===================================
    # DELIVERY AND PAYMENT
    # ===================================

    delivery_time = models.CharField(
        max_length=20,
        choices=DELIVERY_CHOICES,
        default='asap'
    )

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_CHOICES,
        default='cash'
    )


    # ===================================
    # ORDER PRICE
    # ===================================

    total_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)]
    )


    # ===================================
    # ORDER STATUS
    # ===================================

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )


    # ===================================
    # TIMESTAMPS
    # ===================================

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    confirmed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    preparing_at = models.DateTimeField(
        null=True,
        blank=True
    )

    ready_at = models.DateTimeField(
        null=True,
        blank=True
    )

    completed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    cancelled_at = models.DateTimeField(
        null=True,
        blank=True
    )


    # ===================================
    # MODEL CONFIGURATION
    # ===================================

    class Meta:

        ordering = ['-created_at']

        indexes = [
            models.Index(
                fields=['status', 'created_at']
            ),
        ]


    def __str__(self):

        return f"Order #{self.id}"


# ===================================
# ORDER ITEM MODEL
# ===================================

class OrderItem(models.Model):

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items'
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT
    )

    quantity = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)]
    )

    unit_price = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )


    @property
    def line_total(self):

        return self.unit_price * self.quantity


    def __str__(self):

        return f"{self.quantity} x {self.product.name}"
