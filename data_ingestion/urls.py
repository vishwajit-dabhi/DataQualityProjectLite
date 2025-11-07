from django.urls import path
from . import views

urlpatterns = [
    # Template Views
    path('', views.UploadPageView.as_view(), name='upload_page'),
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),
    path('details/<int:upload_id>/', views.DuplicateDetailView.as_view(), name='duplicate_detail'),
    
    # API Endpoint for Status Check (used by dashboard JS)
    path('api/status/<int:upload_id>/', views.UploadStatusApiView.as_view(), name='api_status'),
]