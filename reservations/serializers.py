
from rest_framework import serializers

from .models import Reservation


# ===================================
# AVAILABILITY REQUEST SERIALIZER
# ===================================

class AvailabilitySerializer(serializers.Serializer):

    date = serializers.DateField()

    guests = serializers.IntegerField(
        min_value=1,
        max_value=6
    )


# ===================================
# RESERVATION CREATE SERIALIZER
# ===================================

class ReservationCreateSerializer(serializers.ModelSerializer):

    number_of_guests = serializers.IntegerField(
        min_value=1,
        max_value=6
    )

    table_number = serializers.IntegerField(
        source='table.table_number',
        read_only=True
    )

    class Meta:

        model = Reservation

        fields = [
            'id',
            'full_name',
            'email',
            'phone',
            'start_time',
            'end_time',
            'number_of_guests',
            'special_requests',
            'table_number',
            'status',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'end_time',
            'table_number',
            'status',
            'created_at',
        ]
