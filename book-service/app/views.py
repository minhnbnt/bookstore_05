from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Book
from .serializers import BookSerializer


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
            return Response(BookSerializer(book).data, status=status.HTTP_200_OK)

        if "stock" in request.data:
            try:
                stock = int(request.data["stock"])
            except (ValueError, TypeError):
                return Response({"error": "stock must be an integer"}, status=status.HTTP_400_BAD_REQUEST)
            if stock < 0:
                return Response({"error": "stock must be >= 0"}, status=status.HTTP_400_BAD_REQUEST)
            book.stock = stock
            book.save()
            return Response(BookSerializer(book).data, status=status.HTTP_200_OK)

        return Response({"error": "Provide 'stock' or 'reduce_stock'"}, status=status.HTTP_400_BAD_REQUEST)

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