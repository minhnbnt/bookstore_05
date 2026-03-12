from django.urls import path
from .views import ManagerListCreate, ManagerDetail, ManagerLogin, ManagerLogout, ManagerVerify

urlpatterns = [
    path("", ManagerListCreate.as_view()),
    path("<int:pk>/", ManagerDetail.as_view()),
    path("login/", ManagerLogin.as_view()),
    path("logout/", ManagerLogout.as_view()),
    path("verify/", ManagerVerify.as_view()),
]