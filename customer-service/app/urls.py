from django.urls import path
from django.http import JsonResponse
def health(request): return JsonResponse({"status": "ok"})
from .views import (
    CustomerListCreate, CustomerLogin, CustomerDetail,
    CustomerPasswordChange, CustomerVerify,
    CustomerAddressListCreate, CustomerAddressDetail, CustomerAddressSetDefault,
)

urlpatterns = [
    path("", CustomerListCreate.as_view()),
    path("login/", CustomerLogin.as_view()),
    path("verify/", CustomerVerify.as_view()),
    path("<int:pk>/", CustomerDetail.as_view()),
    path("<int:pk>/password/", CustomerPasswordChange.as_view()),
    path("<int:pk>/addresses/", CustomerAddressListCreate.as_view()),
    path("<int:pk>/addresses/<int:addr_id>/", CustomerAddressDetail.as_view()),
    path("<int:pk>/addresses/<int:addr_id>/default/", CustomerAddressSetDefault.as_view()),
]