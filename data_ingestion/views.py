import os
import uuid
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.http import HttpResponse, JsonResponse
from django.db.models import Sum, F
from django.db import models
from .models import UploadStatus, Record
from .jobs import start_csv_job

class UploadPageView(View):
    """Handles the display of the upload form and POST request for file upload."""
    def get(self, request):
        """Display the initial CSV upload form."""
        return render(request, 'data_ingestion/upload.html')

    def post(self, request):
        """Handle the file upload and start the async job."""
        if 'file' not in request.FILES:
            return render(request, 'data_ingestion/upload.html', {'error': 'No file selected.'})

        uploaded_file = request.FILES['file']
        if not uploaded_file.name.endswith('.csv'):
            return render(request, 'data_ingestion/upload.html', {'error': 'File must be a CSV.'})

        # 1. Save the file temporarily
        temp_dir = os.path.join(settings.BASE_DIR, 'temp_uploads')
        os.makedirs(temp_dir, exist_ok=True)
        file_uuid = str(uuid.uuid4())
        file_path = os.path.join(temp_dir, f"{file_uuid}-{uploaded_file.name}")

        try:
            with open(file_path, 'wb+') as destination:
                for chunk in uploaded_file.chunks():
                    destination.write(chunk)
            
            # 2. Create a Pending Upload Status record
            upload_status = UploadStatus.objects.create(
                file_name=uploaded_file.name,
                status='PENDING',
                file_path=file_path
            )

            # 3. Start the asynchronous Threading job
            start_csv_job(upload_status.id, file_path)

            # Redirect to the dashboard to monitor status
            return redirect('dashboard')

        except Exception as e:
            # Handle potential file system or DB errors
            print(f"File upload failed: {e}")
            return render(request, 'data_ingestion/upload.html', {'error': f'An error occurred: {e}'})


class DashboardView(View):
    """Displays the main dashboard with overall metrics and recent uploads."""
    def get(self, request):
        # Overall Metrics - Calculations using Database Expressions
        completed_uploads = UploadStatus.objects.filter(status='COMPLETED')

        base_totals = completed_uploads.aggregate(
            total_uploads=models.Count('id'),
            total_records=models.Sum('total_records'),
            total_skipped=models.Sum('skipped_records'),
            total_duplicates=models.Sum('duplicate_count'),
        )

        record_stats = Record.objects.filter(upload__status='COMPLETED').aggregate(
            total_unique=models.Count('id'),
        )

        aggregate_data = {
            'total_uploads': base_totals['total_uploads'] or 0,
            'total_records': base_totals['total_records'] or 0,
            'total_skipped': base_totals['total_skipped'] or 0,
            'total_duplicates': base_totals['total_duplicates'] or 0,
            'total_unique': record_stats['total_unique'] or 0,
        }
        
        # Recent Uploads
        recent_uploads = UploadStatus.objects.all().order_by('-upload_time')[:10]
        
        context = {
            'aggregate': aggregate_data,
            'recent_uploads': recent_uploads,
        }
        return render(request, 'data_ingestion/dashboard.html', context)

class UploadStatusApiView(View):
    """API endpoint to quickly check the status of a single upload (used by JavaScript)."""
    def get(self, request, upload_id):
        upload_status = get_object_or_404(UploadStatus, pk=upload_id)
        
        # Calculate processing time for display
        duration = upload_status.processing_time()
        processing_time_str = str(duration).split('.')[0] if duration else 'N/A'

        data = {
            'id': upload_status.id,
            'status': upload_status.status,
            'total_records': upload_status.total_records,
            'unique_records': upload_status.unique_records,
            'duplicate_count': upload_status.duplicate_count,
            'processing_time': duration,
            'file_name': upload_status.file_name,
        }
        return JsonResponse(data)


class DuplicateDetailView(View):
    """Displays all records and specifically filters for duplicates in a given upload."""
    def get(self, request, upload_id):
        upload_status = get_object_or_404(UploadStatus, pk=upload_id)
        
        all_records = upload_status.records.all().order_by( 'LastName')
        
        context = {
            'upload_status': upload_status,
            'records': all_records,
        }
        return render(request, 'data_ingestion/duplicate_details.html', context)