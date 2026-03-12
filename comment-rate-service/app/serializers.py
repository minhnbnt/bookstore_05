from rest_framework import serializers
from .models import Review, ReviewHelpful, BookRatingSummary


class ReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = '__all__'


class ReviewCreateSerializer(serializers.Serializer):
    book_id = serializers.IntegerField()
    customer_id = serializers.IntegerField()
    order_id = serializers.IntegerField()
    rating = serializers.IntegerField(min_value=1, max_value=5)
    title = serializers.CharField(required=False, default='')
    body = serializers.CharField(required=False, default='')


class BookRatingSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = BookRatingSummary
        fields = '__all__'