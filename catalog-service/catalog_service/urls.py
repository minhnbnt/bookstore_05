from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("categories/", include("app.category_urls")),
    path("tags/", include("app.tag_urls")),
    path("catalog/books/", include("app.urls")),
]