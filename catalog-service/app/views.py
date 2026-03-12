from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Category, Tag, BookCatalog
from .serializers import CategorySerializer, TagSerializer, BookCatalogSerializer


# ─── Category Views ───

class CategoryListCreate(APIView):
    def get(self, request):
        categories = Category.objects.all()
        return Response(CategorySerializer(categories, many=True).data)

    def post(self, request):
        serializer = CategorySerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class CategoryBooks(APIView):
    """GET books in a category by slug."""
    def get(self, request, slug):
        try:
            category = Category.objects.get(slug=slug)
        except Category.DoesNotExist:
            return Response({"error": "Category not found"}, status=status.HTTP_404_NOT_FOUND)
        catalogs = BookCatalog.objects.filter(category=category)
        return Response(BookCatalogSerializer(catalogs, many=True).data)


# ─── Tag Views ───

class TagList(APIView):
    def get(self, request):
        tags = Tag.objects.all()
        return Response(TagSerializer(tags, many=True).data)


# ─── BookCatalog Views ───

class BookCatalogListCreate(APIView):
    def get(self, request):
        catalogs = BookCatalog.objects.select_related('category').prefetch_related('tags').all()
        return Response(BookCatalogSerializer(catalogs, many=True).data)

    def post(self, request):
        serializer = BookCatalogSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class BookCatalogDetail(APIView):
    def _get_catalog(self, book_id):
        try:
            return BookCatalog.objects.select_related('category').prefetch_related('tags').get(book_id=book_id)
        except BookCatalog.DoesNotExist:
            return None

    def get(self, request, book_id):
        catalog = self._get_catalog(book_id)
        if not catalog:
            return Response({"error": "Catalog entry not found"}, status=status.HTTP_404_NOT_FOUND)
        return Response(BookCatalogSerializer(catalog).data)

    def put(self, request, book_id):
        catalog = self._get_catalog(book_id)
        if not catalog:
            return Response({"error": "Catalog entry not found"}, status=status.HTTP_404_NOT_FOUND)
        serializer = BookCatalogSerializer(catalog, data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, book_id):
        catalog = self._get_catalog(book_id)
        if not catalog:
            return Response({"error": "Catalog entry not found"}, status=status.HTTP_404_NOT_FOUND)
        catalog.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)