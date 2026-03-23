from django.urls import path
from django.http import JsonResponse
def health(request): return JsonResponse({"status": "ok"})
from .views import (
    ClothingCategoryListCreate,
    ClothingCategoryDetail,
    ClothingItemListCreate,
    ClothingItemDetail,
    ClothingItemAvailability,
    ClothingVariantListCreate,
    ClothingVariantDetail,
    VariantStockView,
    VariantStockRestockView,
    VariantStockLogsView,
    VariantStockReduceView,
    VariantByIdDetail,
)

urlpatterns = [
    path("categories/", ClothingCategoryListCreate.as_view()),
    path("categories/<slug:slug>/", ClothingCategoryDetail.as_view()),
    path("", ClothingItemListCreate.as_view()),
    path("<int:pk>/", ClothingItemDetail.as_view()),
    path("<int:pk>/availability/", ClothingItemAvailability.as_view()),
    path("<int:clothing_id>/variants/", ClothingVariantListCreate.as_view()),
    path(
        "<int:clothing_id>/variants/<int:variant_id>/",
        ClothingVariantDetail.as_view(),
    ),
    path("variants/<int:variant_id>/", VariantByIdDetail.as_view()),
    path(
        "<int:clothing_id>/variants/<int:variant_id>/stock/",
        VariantStockView.as_view(),
    ),
    path(
        "<int:clothing_id>/variants/<int:variant_id>/stock/restock/",
        VariantStockRestockView.as_view(),
    ),
    path(
        "<int:clothing_id>/variants/<int:variant_id>/stock/logs/",
        VariantStockLogsView.as_view(),
    ),
    path(
        "<int:clothing_id>/variants/<int:variant_id>/stock/reduce/",
        VariantStockReduceView.as_view(),
    ),
]
