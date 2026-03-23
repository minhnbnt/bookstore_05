from django.contrib import admin
from django.urls import path
from app import views

urlpatterns = [
    path('admin/', admin.site.urls),

    # ─── Public pages ───
    path('', views.home, name='home'),
    path('books/', views.book_list, name='book_list'),
    path('books/<int:book_id>/', views.book_detail, name='book_detail'),
    path('cart/<int:customer_id>/', views.view_cart, name='cart'),

    # ─── Customer Auth ───
    path('register/', views.register, name='register'),
    path('login/', views.login, name='login'),
    path('logout/', views.logout, name='logout'),

    # ─── Customer Profile ───
    path('profile/', views.customer_profile, name='profile'),
    path('profile/update/', views.customer_update_profile, name='customer_update_profile'),
    path('profile/password/', views.customer_change_password, name='customer_change_password'),
    path('profile/addresses/add/', views.customer_add_address, name='customer_add_address'),
    path('profile/addresses/<int:addr_id>/delete/', views.customer_delete_address, name='customer_delete_address'),

    # ─── Cart actions ───
    path('books/<int:book_id>/add-to-cart/', views.add_to_cart, name='add_to_cart'),
    path('books/<int:book_id>/add-to-cart/ajax/', views.add_to_cart_ajax, name='add_to_cart_ajax'),
    path('cart/remove/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('cart/remove/<int:item_id>/ajax/', views.remove_from_cart_ajax, name='remove_from_cart_ajax'),
    path('cart/update/<int:item_id>/', views.update_cart_item, name='update_cart_item'),
    path('cart/update/<int:item_id>/ajax/', views.update_cart_item_ajax, name='update_cart_item_ajax'),

    # ─── Checkout ───
    path('checkout/', views.checkout, name='checkout'),

    # ─── Orders (customer-facing) ───
    path('orders/', views.order_list, name='order_list'),
    path('orders/<int:order_id>/', views.order_detail, name='order_detail'),
    path('orders/<int:order_id>/track/', views.order_track, name='order_track'),
    path('orders/<int:order_id>/cancel/', views.order_cancel, name='order_cancel'),

    # ─── Reviews (customer-facing) ───
    path('books/<int:book_id>/review/', views.submit_review, name='submit_review'),
    path('reviews/<int:review_id>/helpful/', views.review_helpful, name='review_helpful'),

    # ─── Admin Panel — Auth ───
    path('admin-panel/login/', views.admin_login, name='admin_login'),
    path('admin-panel/logout/', views.admin_logout, name='admin_logout'),

    # ─── Admin Panel — Books ───
    path('admin-panel/books/', views.admin_books, name='admin_books'),
    path('admin-panel/books/add/', views.admin_add_book, name='admin_add_book'),
    path('admin-panel/books/<int:book_id>/edit/', views.admin_edit_book, name='admin_edit_book'),
    path('admin-panel/books/<int:book_id>/delete/', views.admin_delete_book, name='admin_delete_book'),
    path('admin-panel/books/<int:book_id>/catalog/', views.admin_catalog_book, name='admin_catalog_book'),

    # ─── Admin Panel — Categories ───
    path('admin-panel/categories/', views.admin_categories, name='admin_categories'),
    path('admin-panel/categories/add/', views.admin_add_category, name='admin_add_category'),

    # ─── Admin Panel — Orders ───
    path('admin-panel/orders/', views.admin_orders, name='admin_orders'),
    path('admin-panel/orders/<int:order_id>/', views.admin_order_detail, name='admin_order_detail'),
    path('admin-panel/orders/<int:order_id>/status/', views.admin_update_order_status, name='admin_update_order_status'),

    # ─── Admin Panel — Staff ───
    path('admin-panel/staff/', views.admin_staff_list, name='admin_staff_list'),
    path('admin-panel/staff/add/', views.admin_add_staff, name='admin_add_staff'),
    path('admin-panel/staff/<int:staff_id>/toggle/', views.admin_toggle_staff, name='admin_toggle_staff'),
    path('admin-panel/staff/<int:staff_id>/delete/', views.admin_delete_staff, name='admin_delete_staff'),

    # ─── Admin Panel — Managers ───
    path('admin-panel/managers/', views.admin_manager_list, name='admin_manager_list'),
    path('admin-panel/managers/add/', views.admin_add_manager, name='admin_add_manager'),
    path('admin-panel/managers/<int:manager_id>/delete/', views.admin_delete_manager, name='admin_delete_manager'),

    # ─── Admin Panel — Shipments ───
    path('admin-panel/shipments/<int:shipment_id>/status/', views.admin_update_shipment_status, name='admin_update_shipment_status'),
    path('admin-panel/shipments/<int:shipment_id>/assign/', views.admin_assign_shipper, name='admin_assign_shipper'),

    # ─── Clothes (customer-facing) ───
    path('clothes/', views.clothing_list, name='clothing_list'),
    path('clothes/<int:clothing_id>/', views.clothing_detail, name='clothing_detail'),
    path('clothes/<int:clothing_id>/add-to-cart/', views.add_clothing_to_cart, name='add_clothing_to_cart'),
    path('clothes/<int:clothing_id>/add-to-cart/ajax/', views.add_clothing_to_cart_ajax, name='add_clothing_to_cart_ajax'),

    # ─── Admin Panel — Clothes ───
    path('admin-panel/clothes/', views.admin_clothes, name='admin_clothes'),
    path('admin-panel/clothes/add/', views.admin_add_clothing, name='admin_add_clothing'),
    path('admin-panel/clothes/<int:clothing_id>/edit/', views.admin_edit_clothing, name='admin_edit_clothing'),
    path('admin-panel/clothes/<int:clothing_id>/delete/', views.admin_delete_clothing, name='admin_delete_clothing'),
    path('admin-panel/clothes/<int:clothing_id>/variants/add/', views.admin_add_clothing_variant, name='admin_add_clothing_variant'),
    path('admin-panel/clothes/<int:clothing_id>/variants/<int:variant_id>/delete/', views.admin_delete_clothing_variant, name='admin_delete_clothing_variant'),
]