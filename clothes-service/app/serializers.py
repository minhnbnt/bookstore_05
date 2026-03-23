from rest_framework import serializers
from .models import (
    ClothingCategory,
    ClothingItem,
    ClothingVariant,
    StockLog,
)


class ClothingCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ClothingCategory
        fields = "__all__"


class StockLogSerializer(serializers.ModelSerializer):
    variant_sku = serializers.CharField(source="variant.sku", read_only=True)
    clothing_name = serializers.CharField(source="variant.clothing_item.name", read_only=True)

    class Meta:
        model = StockLog
        fields = "__all__"


class ClothingVariantSerializer(serializers.ModelSerializer):
    size_display = serializers.CharField(source="get_size_display", read_only=True)
    color_display = serializers.CharField(source="get_color_display", read_only=True)

    class Meta:
        model = ClothingVariant
        fields = "__all__"


class ClothingVariantCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClothingVariant
        fields = ["size", "color", "stock", "sku"]

    def validate(self, data):
        clothing_item_id = self.context.get("clothing_item_id")
        if clothing_item_id:
            exists = ClothingVariant.objects.filter(
                clothing_item_id=clothing_item_id,
                size=data.get("size"),
                color=data.get("color"),
            ).exists()
            if exists:
                raise serializers.ValidationError(
                    "Variant with this size and color already exists for this item."
                )
        return data


class ClothingItemListSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    total_stock = serializers.IntegerField(read_only=True)
    has_stock = serializers.SerializerMethodField()

    class Meta:
        model = ClothingItem
        fields = [
            "id",
            "name",
            "category",
            "category_name",
            "price",
            "material",
            "image_url",
            "is_available",
            "total_stock",
            "has_stock",
            "created_at",
        ]

    def get_has_stock(self, obj):
        return obj.total_stock > 0


class ClothingItemDetailSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    category_slug = serializers.CharField(source="category.slug", read_only=True)
    variants = ClothingVariantSerializer(many=True, read_only=True)
    total_stock = serializers.IntegerField(read_only=True)
    available_sizes = serializers.SerializerMethodField()
    available_colors = serializers.SerializerMethodField()

    class Meta:
        model = ClothingItem
        fields = "__all__"

    def get_available_sizes(self, obj):
        sizes = obj.variants.filter(stock__gt=0, is_active=True).values_list(
            "size", flat=True
        )
        return list(sizes)

    def get_available_colors(self, obj):
        colors = obj.variants.filter(stock__gt=0, is_active=True).values_list(
            "color", flat=True
        )
        return list(set(colors))


class ClothingItemCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClothingItem
        fields = [
            "name",
            "category",
            "price",
            "material",
            "description",
            "image_url",
            "search_name",
            "is_available",
        ]
