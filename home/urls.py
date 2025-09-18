from django.urls import path
from home import views

urlpatterns = [
    path('', views.home, name='home'),  # home page at '/'
    path('add-to-cart/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
]
