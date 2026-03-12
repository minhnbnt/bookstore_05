from django.urls import path
from .views import PersonalRecommendations, SimilarBooksView, TrendingBooks, RecomputeRecommendations

urlpatterns = [
    path("<int:customer_id>/", PersonalRecommendations.as_view()),
    path("similar/<int:book_id>/", SimilarBooksView.as_view()),
    path("trending/", TrendingBooks.as_view()),
    path("recompute/<int:customer_id>/", RecomputeRecommendations.as_view()),
]