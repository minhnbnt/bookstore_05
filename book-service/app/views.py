from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Book, StockLog
from .serializers import BookSerializer, StockLogSerializer


class BookListCreate(APIView):
    def get(self, request):
        books = Book.objects.all()
        serializer = BookSerializer(books, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = BookSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class BookDetail(APIView):
    def get(self, request, pk):
        try:
            book = Book.objects.get(pk=pk)
        except Book.DoesNotExist:
            return Response({"error": "Book not found"}, status=status.HTTP_404_NOT_FOUND)

        serializer = BookSerializer(book)
        return Response(serializer.data)

    def put(self, request, pk):
        try:
            book = Book.objects.get(pk=pk)
        except Book.DoesNotExist:
            return Response({"error": "Book not found"}, status=status.HTTP_404_NOT_FOUND)

        serializer = BookSerializer(book, data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    def delete(self, request, pk):
        try:
            book = Book.objects.get(pk=pk)
        except Book.DoesNotExist:
            return Response({"error": "Book not found"}, status=status.HTTP_404_NOT_FOUND)

        book.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    def patch(self, request, pk):
        try:
            book = Book.objects.get(pk=pk)
        except Book.DoesNotExist:
            return Response({"error": "Book not found"}, status=status.HTTP_404_NOT_FOUND)

        # Chỉ cho phép cập nhật stock qua PATCH
        # Hỗ trợ: { "stock": N } hoặc { "reduce_stock": N } (trừ đi N)
        if "reduce_stock" in request.data:
            try:
                amount = int(request.data["reduce_stock"])
            except (ValueError, TypeError):
                return Response({"error": "reduce_stock must be an integer"}, status=status.HTTP_400_BAD_REQUEST)
            if amount < 0:
                return Response({"error": "reduce_stock must be >= 0"}, status=status.HTTP_400_BAD_REQUEST)
            book.stock = max(0, book.stock - amount)
            book.save()

            StockLog.objects.create(
                book=book, delta=-amount,
                reason=request.data.get("reason", "order"),
                reference_id=request.data.get("reference_id"),
            )

            return Response(BookSerializer(book).data, status=status.HTTP_200_OK)

        if "stock" in request.data:
            try:
                stock = int(request.data["stock"])
            except (ValueError, TypeError):
                return Response({"error": "stock must be an integer"}, status=status.HTTP_400_BAD_REQUEST)
            if stock < 0:
                return Response({"error": "stock must be >= 0"}, status=status.HTTP_400_BAD_REQUEST)
            old_stock = book.stock
            book.stock = stock
            book.save()

            delta = stock - old_stock
            StockLog.objects.create(
                book=book, delta=delta,
                reason=request.data.get("reason", "adjustment"),
                reference_id=request.data.get("reference_id"),
            )

            return Response(BookSerializer(book).data, status=status.HTTP_200_OK)

        return Response({"error": "Provide 'stock' or 'reduce_stock'"}, status=status.HTTP_400_BAD_REQUEST)


class BookStockView(APIView):
    """GET current stock for a book."""
    def get(self, request, pk):
        try:
            book = Book.objects.get(pk=pk)
        except Book.DoesNotExist:
            return Response({"error": "Book not found"}, status=status.HTTP_404_NOT_FOUND)
        return Response({"id": book.id, "stock": book.stock, "is_available": book.is_available})


class BookRestockView(APIView):
    """POST to restock a book. Body: { "quantity": N, "reason": "restock" }"""
    def post(self, request, pk):
        try:
            book = Book.objects.get(pk=pk)
        except Book.DoesNotExist:
            return Response({"error": "Book not found"}, status=status.HTTP_404_NOT_FOUND)

        quantity = request.data.get("quantity", 0)
        try:
            quantity = int(quantity)
        except (ValueError, TypeError):
            return Response({"error": "quantity must be an integer"}, status=status.HTTP_400_BAD_REQUEST)
        if quantity <= 0:
            return Response({"error": "quantity must be > 0"}, status=status.HTTP_400_BAD_REQUEST)

        book.stock += quantity
        book.save()

        StockLog.objects.create(
            book=book, delta=quantity,
            reason=request.data.get("reason", "restock"),
        )

        return Response(BookSerializer(book).data)


class BookStockLogsView(APIView):
    """GET stock history logs for a book."""
    def get(self, request, pk):
        try:
            book = Book.objects.get(pk=pk)
        except Book.DoesNotExist:
            return Response({"error": "Book not found"}, status=status.HTTP_404_NOT_FOUND)
        logs = StockLog.objects.filter(book=book).order_by("-created_at")
        serializer = StockLogSerializer(logs, many=True)
        return Response(serializer.data)


class BookAvailabilityView(APIView):
    """PATCH to toggle book availability. Body: { "is_available": true/false }"""
    def patch(self, request, pk):
        try:
            book = Book.objects.get(pk=pk)
        except Book.DoesNotExist:
            return Response({"error": "Book not found"}, status=status.HTTP_404_NOT_FOUND)

        is_available = request.data.get("is_available")
        if is_available is None:
            return Response({"error": "Provide 'is_available'"}, status=status.HTTP_400_BAD_REQUEST)

        book.is_available = bool(is_available)
        book.save()
        return Response(BookSerializer(book).data)