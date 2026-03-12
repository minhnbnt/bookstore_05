from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("reviews/", include("app.review_urls")),
    path("ratings/", include("app.rating_urls")),
]