from rest_framework import serializers
from .models import Book, StockLog


class BookSerializer(serializers.ModelSerializer):
    class Meta:
        model = Book
        fields = "__all__"


class StockLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockLog
        fields = "__all__"