from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("recommend/", include("app.recommend_urls")),
    path("events/", include("app.event_urls")),
]