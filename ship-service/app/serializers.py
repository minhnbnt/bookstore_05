from rest_framework import serializers
from .models import Shipment, ShipmentLog


class ShipmentLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = ShipmentLog
        fields = '__all__'


class ShipmentSerializer(serializers.ModelSerializer):
    logs = ShipmentLogSerializer(many=True, read_only=True)

    class Meta:
        model = Shipment
        fields = [
            'id', 'order_id', 'staff_id', 'status', 'tracking_code',
            'estimated_date', 'delivered_at', 'recipient_name',
            'recipient_phone', 'address', 'created_at', 'updated_at',
            'logs',
        ]