
from django.core.exceptions import ValidationError
from rest_framework import serializers

from .models import Order, OrderItem
from .services import create_order


# ===================================
# ORDER ITEM SERIALIZER
# ===================================

class OrderItemSerializer(serializers.ModelSerializer):

    quantity = serializers.IntegerField(min_value=1)

    unit_price = serializers.DecimalField(
        max_digits=8,
        decimal_places=2,
        read_only=True
    )

    line_total = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        read_only=True
    )

    product_name = serializers.CharField(
        source='product.name',
        read_only=True
    )

    class Meta:

        model = OrderItem

        fields = [
            'product',
            'product_name',
            'quantity',
            'unit_price',
            'line_total',
        ]


# ===================================
# ORDER SERIALIZER
# ===================================

class OrderSerializer(serializers.ModelSerializer):

    items = OrderItemSerializer(
        many=True,
        allow_empty=False
    )

    customer_name = serializers.CharField(
        max_length=100
    )

    customer_email = serializers.EmailField(
        max_length=254,
        required=True,
        allow_blank=False
    )

    customer_phone = serializers.CharField(
        max_length=20
    )

    customer_address = serializers.CharField(
        max_length=255
    )

    payment_method = serializers.ChoiceField(
        choices=Order.PAYMENT_CHOICES,
        default='cash'
    )

    delivery_time = serializers.ChoiceField(
        choices=Order.DELIVERY_CHOICES,
        default='asap'
    )

    class Meta:

        model = Order

        fields = [
            'id',
            'customer',
            'customer_name',
            'customer_email',
            'customer_phone',
            'customer_address',
            'payment_method',
            'delivery_time',
            'items',
            'total_price',
            'status',
            'created_at',
            'updated_at',
            'confirmed_at',
            'preparing_at',
            'ready_at',
            'completed_at',
            'cancelled_at',
        ]

        read_only_fields = [
            'id',
            'customer',
            'total_price',
            'status',
            'created_at',
            'updated_at',
            'confirmed_at',
            'preparing_at',
            'ready_at',
            'completed_at',
            'cancelled_at',
        ]


    # ===================================
    # CREATE ORDER THROUGH SERVICE
    # ===================================

    def create(self, validated_data):

        items_data = validated_data.pop('items')

        items = [
            {
                'product_id': item['product'].id,
                'quantity': item['quantity'],
            }
            for item in items_data
        ]

        try:

            return create_order(
                items=items,
                **validated_data
            )

        except ValidationError as error:

            if hasattr(error, 'message_dict'):

                raise serializers.ValidationError(
                    error.message_dict
                ) from error

            raise serializers.ValidationError(
                error.messages
            ) from error
