from rest_framework import serializers
from .models import UploadStatus, Record

class RecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = Record
        fields = '__all__'

class UploadStatusSerializer(serializers.ModelSerializer):
    processing_duration = serializers.SerializerMethodField()

    class Meta:
        model = UploadStatus
        fields = [
            'id', 'file_name', 'upload_time', 'status', 
            'total_records', 'unique_records', 'duplicate_count',
            'processing_duration'
        ]

    def get_processing_duration(self, obj):
        duration = obj.processing_time()
        if duration:
            total_seconds = int(duration.total_seconds())
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            seconds = total_seconds % 60
            milliseconds = duration.microseconds // 1000
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{milliseconds:03d}"
        return None