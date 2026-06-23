from rest_framework import serializers
from django.contrib.auth.models import User
import re

class RegisterSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('username', 'email', 'password')

    # ADD THIS EXACT FUNCTION TO YOUR SERIALIZER:
    def validate_email(self, value):
        # This regex forces the email to have a format like name@domain.com
        if not re.match(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$", value):
            raise serializers.ValidationError("Please enter a valid email address (e.g., name@gmail.com)")
        return value