import requests
from collections import Counter

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import UserBehavior, RecommendationCache, SimilarBooks
from .serializers import UserBehaviorSerializer

ORDER_SERVICE_URL = "http://order-service:8000"
CATALOG_SERVICE_URL = "http://catalog-service:8000"
BOOK_SERVICE_URL = "http://book-service:8000"


class PersonalRecommendations(APIView):
    """GET: personal recommendations for a customer."""

    def get(self, request, customer_id):
        # Try cache first
        try:
            cache = RecommendationCache.objects.get(customer_id=customer_id)
            return Response({
                "customer_id": customer_id,
                "book_ids": cache.book_ids,
                "algorithm": cache.algorithm,
                "computed_at": cache.computed_at.isoformat(),
            })
        except RecommendationCache.DoesNotExist:
            pass

        # Compute simple recommendations
        # Get books this customer has interacted with
        events = UserBehavior.objects.filter(customer_id=customer_id)
        interacted_books = set(events.values_list('book_id', flat=True))

        if not interacted_books:
            # Fall back to trending
            return self._trending_fallback()

        # Find other customers who bought same books
        similar_customers = UserBehavior.objects.filter(
            book_id__in=interacted_books,
            event_type='purchase',
        ).exclude(
            customer_id=customer_id,
        ).values_list('customer_id', flat=True).distinct()

        # Get books those customers bought that this customer hasn't
        recommended = UserBehavior.objects.filter(
            customer_id__in=similar_customers,
            event_type='purchase',
        ).exclude(
            book_id__in=interacted_books,
        ).values_list('book_id', flat=True)

        counter = Counter(recommended)
        top_ids = [bid for bid, _ in counter.most_common(10)]

        # Cache result
        cache, _ = RecommendationCache.objects.update_or_create(
            customer_id=customer_id,
            defaults={'book_ids': top_ids, 'algorithm': 'simple_collab'},
        )

        return Response({
            "customer_id": customer_id,
            "book_ids": top_ids,
            "algorithm": "simple_collab",
        })

    def _trending_fallback(self):
        trending = UserBehavior.objects.filter(
            event_type='purchase',
        ).values_list('book_id', flat=True)
        counter = Counter(trending)
        top_ids = [bid for bid, _ in counter.most_common(10)]
        return Response({
            "customer_id": None,
            "book_ids": top_ids,
            "algorithm": "trending_fallback",
        })


class SimilarBooksView(APIView):
    """GET: similar books for a given book."""

    def get(self, request, book_id):
        try:
            similar = SimilarBooks.objects.get(book_id=book_id)
            return Response({
                "book_id": book_id,
                "similar_ids": similar.similar_ids,
            })
        except SimilarBooks.DoesNotExist:
            pass

        # Compute: find customers who bought this book, then what else they bought
        buyers = UserBehavior.objects.filter(
            book_id=book_id, event_type='purchase',
        ).values_list('customer_id', flat=True).distinct()

        other_books = UserBehavior.objects.filter(
            customer_id__in=buyers,
            event_type='purchase',
        ).exclude(
            book_id=book_id,
        ).values_list('book_id', flat=True)

        counter = Counter(other_books)
        similar_ids = [bid for bid, _ in counter.most_common(10)]

        SimilarBooks.objects.update_or_create(
            book_id=book_id,
            defaults={'similar_ids': similar_ids},
        )

        return Response({
            "book_id": book_id,
            "similar_ids": similar_ids,
        })


class TrendingBooks(APIView):
    """GET: trending books (most purchased recently)."""

    def get(self, request):
        from django.utils import timezone
        from datetime import timedelta

        since = timezone.now() - timedelta(days=30)
        purchases = UserBehavior.objects.filter(
            event_type='purchase',
            created_at__gte=since,
        ).values_list('book_id', flat=True)

        counter = Counter(purchases)
        top_ids = [bid for bid, _ in counter.most_common(20)]

        return Response({
            "trending_book_ids": top_ids,
            "period_days": 30,
        })


class EventCreate(APIView):
    """POST: record a user behavior event."""

    def post(self, request):
        serializer = UserBehaviorSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class RecomputeRecommendations(APIView):
    """POST: force recompute recommendations for a customer."""

    def post(self, request, customer_id):
        # Delete cache to force recompute
        RecommendationCache.objects.filter(customer_id=customer_id).delete()
        # Trigger recompute by calling the recommendations endpoint logic
        view = PersonalRecommendations()
        view.request = request
        return view.get(request, customer_id)