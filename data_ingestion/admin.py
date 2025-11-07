from django.contrib import admin
from .models import UploadStatus, Record
# Register your models here.
admin.site.register(UploadStatus)
admin.site.register(Record)