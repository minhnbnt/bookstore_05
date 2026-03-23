from django.urls import path
from django.http import JsonResponse
def health(request): return JsonResponse({"status": "ok"})
from .views import (
    ShipmentCreate, ShipmentDetail, ShipmentByOrder,
    ShipmentStatusUpdate, ShipmentTrack, ShipmentAssign,
)

urlpatterns = [
    path("", ShipmentCreate.as_view()),
    path("<int:pk>/", ShipmentDetail.as_view()),
    path("order/<int:order_id>/", ShipmentByOrder.as_view()),
    path("<int:pk>/status/", ShipmentStatusUpdate.as_view()),
    path("<int:pk>/track/", ShipmentTrack.as_view()),
    path("<int:pk>/assign/", ShipmentAssign.as_view()),
]