from rest_framework import serializers
from .models import UserBehavior, RecommendationCache, SimilarBooks


class UserBehaviorSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserBehavior
        fields = '__all__'


class RecommendationCacheSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecommendationCache
        fields = '__all__'


class SimilarBooksSerializer(serializers.ModelSerializer):
    class Meta:
        model = SimilarBooks
        fields = '__all__'