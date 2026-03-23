from django.urls import path
from django.http import JsonResponse
def health(request): return JsonResponse({"status": "ok"})
from .views import (
    PaymentListCreate, PaymentDetail, PaymentByOrder,
    PaymentConfirm, PaymentRefund, PaymentWebhook,
)

urlpatterns = [
    path("", PaymentListCreate.as_view()),
    path("<int:pk>/", PaymentDetail.as_view()),
    path("order/<int:order_id>/", PaymentByOrder.as_view()),
    path("<int:pk>/confirm/", PaymentConfirm.as_view()),
    path("<int:pk>/refund/", PaymentRefund.as_view()),
    path("webhook/", PaymentWebhook.as_view()),
]