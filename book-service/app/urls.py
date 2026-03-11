from django.urls import path
from .views import BookListCreate, BookDetail

urlpatterns = [
    path("", BookListCreate.as_view()),
    path("<int:pk>/", BookDetail.as_view()),
]