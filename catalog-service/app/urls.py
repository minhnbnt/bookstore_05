from django.urls import path
from .views import BookCatalogListCreate, BookCatalogDetail

urlpatterns = [
    path("", BookCatalogListCreate.as_view()),
    path("<int:book_id>/", BookCatalogDetail.as_view()),
]