from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('upload/', views.upload_csv, name='upload_csv'),
    path('export/', views.export_csv, name='export_csv'),
    path('api/chart-data/', views.chart_data, name='chart_data'),
]