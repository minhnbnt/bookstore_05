from django.contrib import admin
from django.urls import path
from app import views

urlpatterns = [
    path('admin/', admin.site.urls),

    # Pages
    path('', views.home, name='home'),
    path('books/', views.book_list, name='book_list'),
    path('books/<int:book_id>/', views.book_detail, name='book_detail'),
    path('cart/<int:customer_id>/', views.view_cart, name='cart'),

    # Auth
    path('register/', views.register, name='register'),
    path('login/', views.login, name='login'),
    path('logout/', views.logout, name='logout'),

    # Cart actions
    path('books/<int:book_id>/add-to-cart/', views.add_to_cart, name='add_to_cart'),
    path('books/<int:book_id>/add-to-cart/ajax/', views.add_to_cart_ajax, name='add_to_cart_ajax'),
    path('cart/remove/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('cart/remove/<int:item_id>/ajax/', views.remove_from_cart_ajax, name='remove_from_cart_ajax'),
    path('cart/update/<int:item_id>/', views.update_cart_item, name='update_cart_item'),
    path('cart/update/<int:item_id>/ajax/', views.update_cart_item_ajax, name='update_cart_item_ajax'),

    # Checkout
    path('checkout/', views.checkout, name='checkout'),

    # Admin panel
    path('admin-panel/login/',                          views.admin_login,        name='admin_login'),
    path('admin-panel/logout/',                         views.admin_logout,       name='admin_logout'),
    path('admin-panel/books/',                          views.admin_books,        name='admin_books'),
    path('admin-panel/books/add/',                      views.admin_add_book,     name='admin_add_book'),
    path('admin-panel/books/<int:book_id>/edit/',       views.admin_edit_book,    name='admin_edit_book'),
    path('admin-panel/books/<int:book_id>/delete/',     views.admin_delete_book,  name='admin_delete_book'),
]