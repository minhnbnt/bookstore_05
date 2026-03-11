from django.urls import path
from .views import CustomerListCreate, CustomerLogin

urlpatterns = [
    path("", CustomerListCreate.as_view()),
    path("login/", CustomerLogin.as_view()),
]