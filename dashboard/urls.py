from django.urls import path
from . import views

urlpatterns = [
    # Dashboard home
    path('', views.dashboard_index, name='dashboard_index'),

    # Product management
    path('products/', views.product_list, name='dashboard_products'),
    path('products/add/', views.product_create, name='dashboard_product_create'),
    path('products/<int:pk>/edit/', views.product_edit, name='dashboard_product_edit'),
    path('products/<int:pk>/delete/', views.product_delete, name='dashboard_product_delete'),
    path('products/image/<int:pk>/delete/', views.product_image_delete, name='dashboard_product_image_delete'),

    # Categories
    path('categories/', views.category_manage, name='dashboard_categories'),

    # Treatments
    path('treatments/', views.treatment_list, name='dashboard_treatments'),
    path('treatments/add/', views.treatment_create, name='dashboard_treatment_create'),
    path('treatments/<int:pk>/edit/', views.treatment_edit, name='dashboard_treatment_edit'),
    path('treatments/<int:pk>/delete/', views.treatment_delete, name='dashboard_treatment_delete'),

    # Home remedies
    path('remedies/', views.remedy_list, name='dashboard_remedies'),
    path('remedies/add/', views.remedy_create, name='dashboard_remedy_create'),
    path('remedies/<int:pk>/edit/', views.remedy_edit, name='dashboard_remedy_edit'),
    path('remedies/<int:pk>/delete/', views.remedy_delete, name='dashboard_remedy_delete'),

    # Orders
    path('orders/', views.order_list, name='dashboard_orders'),
    path('orders/<int:pk>/', views.order_detail, name='dashboard_order_detail'),

    # Users
    path('users/', views.user_list, name='dashboard_users'),
    path('users/<int:pk>/toggle/', views.user_toggle, name='dashboard_user_toggle'),
    path('users/<int:pk>/role/', views.user_role, name='dashboard_user_role'),

    # Reviews
    path('reviews/', views.review_list, name='dashboard_reviews'),
    path('reviews/<int:pk>/toggle/', views.review_toggle, name='dashboard_review_toggle'),
    path('reviews/<int:pk>/delete/', views.review_delete, name='dashboard_review_delete'),

    # Messages
    path('messages/', views.message_list, name='dashboard_messages'),
    path('messages/<int:pk>/read/', views.message_read, name='dashboard_message_read'),
    path('messages/<int:pk>/delete/', views.message_delete, name='dashboard_message_delete'),

    # About Section
    path('about/', views.about_manage, name='dashboard_about'),
]
