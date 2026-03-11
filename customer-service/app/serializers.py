from rest_framework import serializers
from .models import Customer


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ["id", "name", "email", "password_hash"]
        extra_kwargs = {
            "password_hash": {"write_only": True},
        }