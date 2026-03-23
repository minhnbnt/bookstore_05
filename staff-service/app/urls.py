from django.urls import path
from django.http import JsonResponse
def health(request): return JsonResponse({"status": "ok"})
from .views import StaffListCreate, StaffDetail, StaffLogin, StaffLogout, StaffVerify

urlpatterns = [
    path("", StaffListCreate.as_view()),
    path("<int:pk>/", StaffDetail.as_view()),
    path("login/", StaffLogin.as_view()),
    path("logout/", StaffLogout.as_view()),
    path("verify/", StaffVerify.as_view()),
]