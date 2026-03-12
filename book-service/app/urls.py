from django.urls import path
from .views import BookListCreate, BookDetail, BookStockView, BookRestockView, BookStockLogsView, BookAvailabilityView

urlpatterns = [
    path("", BookListCreate.as_view()),
    path("<int:pk>/", BookDetail.as_view()),
    path("<int:pk>/stock/", BookStockView.as_view()),
    path("<int:pk>/stock/restock/", BookRestockView.as_view()),
    path("<int:pk>/stock/logs/", BookStockLogsView.as_view()),
    path("<int:pk>/availability/", BookAvailabilityView.as_view()),
]