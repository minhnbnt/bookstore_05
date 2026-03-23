from django.urls import path
from django.http import JsonResponse

def health(request):
    return JsonResponse({"status": "ok"})

from .views import BookCatalogListCreate, BookCatalogDetail

urlpatterns = [
    path("health/", health, name="health"),
    path("", BookCatalogListCreate.as_view()),
    path("<int:book_id>/", BookCatalogDetail.as_view()),
]