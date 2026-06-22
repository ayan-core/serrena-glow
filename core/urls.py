from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('all-products/', views.all_products, name='all_products'), 
    path('treatments/', views.treatment_list, name='treatment_list'),
    path('home-remedies/', views.home_remedy_list, name='home_remedy_list'),  
    
]
