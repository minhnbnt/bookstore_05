from rest_framework import serializers
from .models import Order, OrderItem, OrderStatusLog


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = '__all__'


class OrderStatusLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderStatusLog
        fields = '__all__'


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            'id', 'customer_id', 'status', 'total_amount',
            'shipping_address', 'note', 'created_at', 'updated_at',
            'items',
        ]


class OrderCreateSerializer(serializers.Serializer):
    """Used to validate checkout request from api-gateway."""
    customer_id = serializers.IntegerField()
    shipping_address = serializers.JSONField(default=dict)
    note = serializers.CharField(required=False, default='')
    items = serializers.ListField(child=serializers.DictField())
    # Each item dict:
    #   Book: { "product_type": "book", "book_id": int, "quantity": int }
    #   Clothing: { "product_type": "clothing", "variant_id": int, "quantity": int }