from django.urls import path
from .views import BookReviewList, ReviewCreate, ReviewDetail, ReviewVisibility, ReviewHelpfulToggle

urlpatterns = [
    path("", ReviewCreate.as_view()),
    path("books/<int:book_id>/", BookReviewList.as_view()),
    path("<int:pk>/", ReviewDetail.as_view()),
    path("<int:pk>/visibility/", ReviewVisibility.as_view()),
    path("<int:pk>/helpful/", ReviewHelpfulToggle.as_view()),
]