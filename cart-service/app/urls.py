from django.urls import path
from .views import CartCreate, AddCartItem, CartItemDetail, ViewCart, ClearCart

urlpatterns = [
    path("", CartCreate.as_view()),
    path("items/", AddCartItem.as_view()),
    path("items/<int:item_id>/", CartItemDetail.as_view()),
    path("<int:customer_id>/", ViewCart.as_view()),
    path("<int:customer_id>/clear/", ClearCart.as_view()),
]