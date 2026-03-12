from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Review, ReviewHelpful, BookRatingSummary
from .serializers import (
    ReviewSerializer, ReviewCreateSerializer,
    BookRatingSummarySerializer,
)


class BookReviewList(APIView):
    """GET reviews for a specific book."""

    def get(self, request, book_id):
        reviews = Review.objects.filter(
            book_id=book_id, is_visible=True
        ).order_by('-created_at')
        return Response(ReviewSerializer(reviews, many=True).data)


class ReviewCreate(APIView):
    """POST: create a new review."""

    def post(self, request):
        serializer = ReviewCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data

        # Check if already reviewed
        if Review.objects.filter(
            book_id=data['book_id'],
            customer_id=data['customer_id'],
            order_id=data['order_id'],
        ).exists():
            return Response(
                {"error": "You already reviewed this book for this order"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        review = Review.objects.create(**data)

        # Update rating summary
        summary, _ = BookRatingSummary.objects.get_or_create(book_id=data['book_id'])
        summary.recalculate()

        return Response(ReviewSerializer(review).data, status=status.HTTP_201_CREATED)


class ReviewDetail(APIView):
    """GET/PUT/DELETE a specific review."""

    def _get_review(self, pk):
        try:
            return Review.objects.get(pk=pk)
        except Review.DoesNotExist:
            return None

    def get(self, request, pk):
        review = self._get_review(pk)
        if not review:
            return Response({"error": "Review not found"}, status=status.HTTP_404_NOT_FOUND)
        return Response(ReviewSerializer(review).data)

    def put(self, request, pk):
        review = self._get_review(pk)
        if not review:
            return Response({"error": "Review not found"}, status=status.HTTP_404_NOT_FOUND)

        review.rating = request.data.get('rating', review.rating)
        review.title = request.data.get('title', review.title)
        review.body = request.data.get('body', review.body)
        review.save()

        summary, _ = BookRatingSummary.objects.get_or_create(book_id=review.book_id)
        summary.recalculate()

        return Response(ReviewSerializer(review).data)

    def delete(self, request, pk):
        review = self._get_review(pk)
        if not review:
            return Response({"error": "Review not found"}, status=status.HTTP_404_NOT_FOUND)
        book_id = review.book_id
        review.delete()

        summary, _ = BookRatingSummary.objects.get_or_create(book_id=book_id)
        summary.recalculate()

        return Response(status=status.HTTP_204_NO_CONTENT)


class ReviewVisibility(APIView):
    """PATCH: toggle review visibility (staff)."""

    def patch(self, request, pk):
        try:
            review = Review.objects.get(pk=pk)
        except Review.DoesNotExist:
            return Response({"error": "Review not found"}, status=status.HTTP_404_NOT_FOUND)

        review.is_visible = request.data.get('is_visible', not review.is_visible)
        review.save()

        summary, _ = BookRatingSummary.objects.get_or_create(book_id=review.book_id)
        summary.recalculate()

        return Response(ReviewSerializer(review).data)


class ReviewHelpfulToggle(APIView):
    """POST: toggle helpful vote."""

    def post(self, request, pk):
        try:
            review = Review.objects.get(pk=pk)
        except Review.DoesNotExist:
            return Response({"error": "Review not found"}, status=status.HTTP_404_NOT_FOUND)

        customer_id = request.data.get('customer_id')
        if not customer_id:
            return Response({"error": "customer_id required"}, status=status.HTTP_400_BAD_REQUEST)

        helpful, created = ReviewHelpful.objects.get_or_create(
            review=review, customer_id=customer_id
        )
        if not created:
            helpful.delete()
            review.helpful_count = max(0, review.helpful_count - 1)
        else:
            review.helpful_count += 1
        review.save()

        return Response({
            "helpful_count": review.helpful_count,
            "is_helpful": created,
        })


class BookRating(APIView):
    """GET rating summary for a book."""

    def get(self, request, book_id):
        summary, _ = BookRatingSummary.objects.get_or_create(book_id=book_id)
        return Response(BookRatingSummarySerializer(summary).data)