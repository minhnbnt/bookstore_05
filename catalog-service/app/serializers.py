from rest_framework import serializers
from .models import Category, Tag, BookCatalog


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'description', 'parent']


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ['id', 'name', 'slug']


class BookCatalogSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True, default=None)
    tag_names = serializers.SerializerMethodField()

    class Meta:
        model = BookCatalog
        fields = [
            'id', 'book_id', 'category', 'category_name',
            'tags', 'tag_names', 'cover_id', 'language',
            'pages', 'publisher', 'published_at',
            'description', 'isbn',
        ]

    def get_tag_names(self, obj):
        return [t.name for t in obj.tags.all()]