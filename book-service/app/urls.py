from django.urls import path
from django.http import JsonResponse
from .views import BookListCreate, BookDetail, BookStockView, BookRestockView, BookStockLogsView, BookAvailabilityView

def health(request):
    return JsonResponse({"status": "ok"})

urlpatterns = [
    path("health/", health, name="health"),
    path("", BookListCreate.as_view()),
    path("<int:pk>/", BookDetail.as_view()),
    path("<int:pk>/stock/", BookStockView.as_view()),
    path("<int:pk>/stock/restock/", BookRestockView.as_view()),
    path("<int:pk>/stock/logs/", BookStockLogsView.as_view()),
    path("<int:pk>/availability/", BookAvailabilityView.as_view()),
]