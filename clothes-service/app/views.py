from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import (
    ClothingCategory,
    ClothingItem,
    ClothingVariant,
    StockLog,
)
from .serializers import (
    ClothingCategorySerializer,
    ClothingItemListSerializer,
    ClothingItemDetailSerializer,
    ClothingItemCreateUpdateSerializer,
    ClothingVariantSerializer,
    ClothingVariantCreateSerializer,
    StockLogSerializer,
)


class ClothingCategoryListCreate(APIView):
    def get(self, request):
        categories = ClothingCategory.objects.all()
        serializer = ClothingCategorySerializer(categories, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = ClothingCategorySerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ClothingCategoryDetail(APIView):
    def get(self, request, slug):
        try:
            category = ClothingCategory.objects.get(slug=slug)
        except ClothingCategory.DoesNotExist:
            return Response(
                {"error": "Category not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = ClothingCategorySerializer(category)
        return Response(serializer.data)

    def put(self, request, slug):
        try:
            category = ClothingCategory.objects.get(slug=slug)
        except ClothingCategory.DoesNotExist:
            return Response(
                {"error": "Category not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = ClothingCategorySerializer(category, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, slug):
        try:
            category = ClothingCategory.objects.get(slug=slug)
        except ClothingCategory.DoesNotExist:
            return Response(
                {"error": "Category not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        category.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ClothingItemListCreate(APIView):
    def get(self, request):
        category_slug = request.query_params.get("category")
        is_available = request.query_params.get("is_available")
        material = request.query_params.get("material")

        items = ClothingItem.objects.all()

        if category_slug:
            items = items.filter(category__slug=category_slug)
        if is_available is not None:
            items = items.filter(is_available=is_available.lower() == "true")
        if material:
            items = items.filter(material=material)

        serializer = ClothingItemListSerializer(items, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = ClothingItemCreateUpdateSerializer(data=request.data)
        if serializer.is_valid():
            item = serializer.save()
            return Response(
                ClothingItemDetailSerializer(item).data,
                status=status.HTTP_201_CREATED,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ClothingItemDetail(APIView):
    def get(self, request, pk):
        try:
            item = ClothingItem.objects.get(pk=pk)
        except ClothingItem.DoesNotExist:
            return Response(
                {"error": "Clothing item not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = ClothingItemDetailSerializer(item)
        return Response(serializer.data)

    def put(self, request, pk):
        try:
            item = ClothingItem.objects.get(pk=pk)
        except ClothingItem.DoesNotExist:
            return Response(
                {"error": "Clothing item not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = ClothingItemCreateUpdateSerializer(item, data=request.data)
        if serializer.is_valid():
            updated_item = serializer.save()
            return Response(ClothingItemDetailSerializer(updated_item).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        try:
            item = ClothingItem.objects.get(pk=pk)
        except ClothingItem.DoesNotExist:
            return Response(
                {"error": "Clothing item not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    def patch(self, request, pk):
        try:
            item = ClothingItem.objects.get(pk=pk)
        except ClothingItem.DoesNotExist:
            return Response(
                {"error": "Clothing item not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        if "is_available" in request.data:
            item.is_available = bool(request.data["is_available"])
            item.save()
            return Response(ClothingItemDetailSerializer(item).data)

        serializer = ClothingItemCreateUpdateSerializer(
            item, data=request.data, partial=True
        )
        if serializer.is_valid():
            updated_item = serializer.save()
            return Response(ClothingItemDetailSerializer(updated_item).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ClothingItemAvailability(APIView):
    def patch(self, request, pk):
        try:
            item = ClothingItem.objects.get(pk=pk)
        except ClothingItem.DoesNotExist:
            return Response(
                {"error": "Clothing item not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        is_available = request.data.get("is_available")
        if is_available is None:
            return Response(
                {"error": "Provide 'is_available'"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        item.is_available = bool(is_available)
        item.save()
        return Response(ClothingItemDetailSerializer(item).data)


class ClothingVariantListCreate(APIView):
    def get(self, request, clothing_id):
        try:
            item = ClothingItem.objects.get(pk=clothing_id)
        except ClothingItem.DoesNotExist:
            return Response(
                {"error": "Clothing item not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        variants = item.variants.all()
        serializer = ClothingVariantSerializer(variants, many=True)
        return Response(serializer.data)

    def post(self, request, clothing_id):
        try:
            item = ClothingItem.objects.get(pk=clothing_id)
        except ClothingItem.DoesNotExist:
            return Response(
                {"error": "Clothing item not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = ClothingVariantCreateSerializer(
            data=request.data, context={"clothing_item_id": clothing_id}
        )
        if serializer.is_valid():
            variant = serializer.save(clothing_item=item)
            return Response(
                ClothingVariantSerializer(variant).data,
                status=status.HTTP_201_CREATED,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ClothingVariantDetail(APIView):
    def get(self, request, clothing_id, variant_id):
        try:
            variant = ClothingVariant.objects.get(pk=variant_id, clothing_item_id=clothing_id)
        except ClothingVariant.DoesNotExist:
            return Response(
                {"error": "Variant not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = ClothingVariantSerializer(variant)
        return Response(serializer.data)

    def put(self, request, clothing_id, variant_id):
        try:
            variant = ClothingVariant.objects.get(pk=variant_id, clothing_item_id=clothing_id)
        except ClothingVariant.DoesNotExist:
            return Response(
                {"error": "Variant not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = ClothingVariantSerializer(variant, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, clothing_id, variant_id):
        try:
            variant = ClothingVariant.objects.get(pk=variant_id, clothing_item_id=clothing_id)
        except ClothingVariant.DoesNotExist:
            return Response(
                {"error": "Variant not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        variant.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class VariantStockView(APIView):
    def get(self, request, clothing_id, variant_id):
        try:
            variant = ClothingVariant.objects.get(pk=variant_id, clothing_item_id=clothing_id)
        except ClothingVariant.DoesNotExist:
            return Response(
                {"error": "Variant not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response({
            "id": variant.id,
            "sku": variant.sku,
            "stock": variant.stock,
            "is_active": variant.is_active,
        })


class VariantStockRestockView(APIView):
    def post(self, request, clothing_id, variant_id):
        try:
            variant = ClothingVariant.objects.get(pk=variant_id, clothing_item_id=clothing_id)
        except ClothingVariant.DoesNotExist:
            return Response(
                {"error": "Variant not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        quantity = request.data.get("quantity", 0)
        try:
            quantity = int(quantity)
        except (ValueError, TypeError):
            return Response(
                {"error": "quantity must be an integer"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if quantity <= 0:
            return Response(
                {"error": "quantity must be > 0"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        variant.stock += quantity
        variant.save()

        StockLog.objects.create(
            variant=variant,
            delta=quantity,
            reason=request.data.get("reason", "restock"),
        )

        return Response(ClothingVariantSerializer(variant).data)


class VariantStockLogsView(APIView):
    def get(self, request, clothing_id, variant_id):
        try:
            variant = ClothingVariant.objects.get(pk=variant_id, clothing_item_id=clothing_id)
        except ClothingVariant.DoesNotExist:
            return Response(
                {"error": "Variant not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        logs = StockLog.objects.filter(variant=variant).order_by("-created_at")
        serializer = StockLogSerializer(logs, many=True)
        return Response(serializer.data)


class VariantStockReduceView(APIView):
    def patch(self, request, clothing_id, variant_id):
        try:
            variant = ClothingVariant.objects.get(pk=variant_id, clothing_item_id=clothing_id)
        except ClothingVariant.DoesNotExist:
            return Response(
                {"error": "Variant not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        reduce_amount = request.data.get("reduce_stock")
        if reduce_amount is None:
            return Response(
                {"error": "Provide 'reduce_stock'"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            amount = int(reduce_amount)
        except (ValueError, TypeError):
            return Response(
                {"error": "reduce_stock must be an integer"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if amount < 0:
            return Response(
                {"error": "reduce_stock must be >= 0"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        variant.stock = max(0, variant.stock - amount)
        variant.save()

        StockLog.objects.create(
            variant=variant,
            delta=-amount,
            reason=request.data.get("reason", "order"),
            reference_id=request.data.get("reference_id"),
        )

        return Response(ClothingVariantSerializer(variant).data)


class VariantByIdDetail(APIView):
    def get(self, request, variant_id):
        try:
            variant = ClothingVariant.objects.select_related("clothing_item").get(pk=variant_id)
        except ClothingVariant.DoesNotExist:
            return Response(
                {"error": "Variant not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        data = ClothingVariantSerializer(variant).data
        data["clothing_name"] = variant.clothing_item.name
        data["clothing_price"] = variant.clothing_item.price
        return Response(data)
