from django.urls import path
from django.http import JsonResponse
def health(request): return JsonResponse({"status": "ok"})
from .views import (
    OrderListCreate, OrderDetail, CustomerOrders,
    OrderStatusUpdate, OrderCancel, OrderLogs,
)

urlpatterns = [
    path("", OrderListCreate.as_view()),
    path("<int:pk>/", OrderDetail.as_view()),
    path("customer/<int:customer_id>/", CustomerOrders.as_view()),
    path("<int:pk>/status/", OrderStatusUpdate.as_view()),
    path("<int:pk>/cancel/", OrderCancel.as_view()),
    path("<int:pk>/logs/", OrderLogs.as_view()),
]