
from decimal import Decimal

from django.db import models
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator


class Product(models.Model):

    # ===================================
    # PRODUCT CATEGORIES
    # ===================================

    CATEGORY_CHOICES = [
        ('starters', 'Starters'),
        ('salads', 'Salads'),
        ('tylixta', 'Pitas'),
        ('skewers', 'Skewers'),
        ('platters', 'Platters'),
        ('drinks', 'Drinks'),
    ]

    # ===================================
    # PRODUCT INFORMATION
    # ===================================

    name = models.CharField(max_length=150)

    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES
    )

    description = models.TextField()

    price = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal('0.01'))
        ]
    )

    # ===================================
    # PRODUCT OFFERS
    # ===================================

    is_on_offer = models.BooleanField(
        default=False
    )

    offer_price = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[
            MinValueValidator(Decimal('0.00'))
        ]
    )

    # ===================================
    # IMAGE & AVAILABILITY
    # ===================================

    image = models.ImageField(
        upload_to='products/',
        blank=True,
        null=True
    )

    available = models.BooleanField(
        default=True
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

    # ===================================
    # MODEL CONFIGURATION
    # ===================================

    class Meta:

        ordering = ['category', 'name']

    # ===================================
    # PRODUCT VALIDATION
    # ===================================

    def clean(self):

        super().clean()

        errors = {}

        if self.is_on_offer:

            if self.offer_price is None:

                errors['offer_price'] = (
                    'An offer price is required '
                    'when the product is on offer.'
                )

            elif (
                self.price is not None
                and self.offer_price >= self.price
            ):

                errors['offer_price'] = (
                    'The offer price must be lower '
                    'than the regular price.'
                )

        if errors:

            raise ValidationError(list(errors.values()))

    # ===================================
    # STRING REPRESENTATION
    # ===================================

    def __str__(self):

        return self.name
