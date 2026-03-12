from django.urls import path
from .views import CategoryListCreate, CategoryBooks

urlpatterns = [
    path("", CategoryListCreate.as_view()),
    path("<slug:slug>/books/", CategoryBooks.as_view()),
]