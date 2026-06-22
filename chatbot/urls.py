from django.urls import path
from . import views

urlpatterns = [
    path('', views.chatbot_api, name='chatbot_api'),
    path('products/', views.product_search_api, name='chatbot_product_search'),
]
