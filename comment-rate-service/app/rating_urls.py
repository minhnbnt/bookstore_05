from django.urls import path
from .views import BookRating

urlpatterns = [
    path("<int:book_id>/", BookRating.as_view()),
]