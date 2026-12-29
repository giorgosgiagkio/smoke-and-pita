
from rest_framework import serializers
from .models import ContactMessage


class ContactMessageSerializer(serializers.ModelSerializer):

    class Meta:
        model = ContactMessage

        fields = [
            'full_name',
            'email',
            'subject',
            'message',
        ]

    def validate_message(self, value):

        if len(value.strip()) < 10:
            raise serializers.ValidationError(
                "Message must contain at least 10 characters."
            )

        if len(value) > 3000:
            raise serializers.ValidationError(
                "Message cannot exceed 3000 characters."
            )

        return value
