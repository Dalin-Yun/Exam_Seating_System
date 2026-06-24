from rest_framework import serializers
from django.contrib.auth.models import User
import re

class RegisterSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('username', 'email', 'password')

    # ADD THIS EXACT FUNCTION TO YOUR SERIALIZER:
    def validate_email(self, value):
        # This regex forces the email to end specifically with @gmail.com
        if not re.match(r"^[a-zA-Z0-9_.+-]+@gmail\.com$", value):
            raise serializers.ValidationError("Only @gmail.com email addresses are allowed.")
        return value
