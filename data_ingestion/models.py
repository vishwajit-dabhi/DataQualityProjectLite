from django.db import models
from django.db.models import UniqueConstraint
from django.core.exceptions import ValidationError
from django.core.validators import validate_email # Implicitly used by EmailField
from django.db.models import Sum
from django.db.models.functions import Lower, Trim

class UploadStatus(models.Model):
    """Tracks the status and metrics of each CSV upload."""
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
    ]

    file_name = models.CharField(max_length=255)
    file_path = models.CharField(max_length=512, blank=True, null=True)
    upload_time = models.DateTimeField(auto_now_add=True)
    start_processing_time = models.DateTimeField(null=True, blank=True)
    end_processing_time = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    total_records = models.IntegerField(default=0)
    # unique_records = models.IntegerField(default=0)
    # duplicate_count = models.IntegerField(default=0)
    skipped_records = models.IntegerField(default=0) 
    failure_cause = models.TextField(blank=True, null=True)
    duplicate_count = models.IntegerField(default=0)

    # @property
    # def duplicate_count(self):
    #     """Dynamically calculates the total number of duplicate records for this upload by summing the duplicate_count field."""
    #     # Summing the value of the duplicate_count field for all associated records
    #     # Assuming 1 is set for a duplicate occurrence, and 0 for a unique record.
    #     result = self.records.aggregate(total=Sum('duplicate_count'))
    #     return result['total'] if result['total'] is not None else 0

    @property
    def unique_records(self):
        """Dynamically calculates the total number of unique records for this upload."""
        # Counting the number of records where duplicate_count is 0 (i.e., marked as unique)
        return self.records.count()

    def processing_time(self):
        if self.start_processing_time and self.end_processing_time:
            return self.end_processing_time - self.start_processing_time
        return None

    def __str__(self):
        return f"{self.file_name} - {self.status}"

class Record(models.Model):
    """Stores the individual records from the CSV."""
    FirstName = models.CharField(max_length=100, blank=False, null=False)
    LastName = models.CharField(max_length=100, blank=False, null=False)
    # EmailField implicitly handles standard email regex validation.
    Email = models.EmailField(max_length=255, blank=False, null=False) 
    Phone = models.CharField(max_length=50, blank=False, null=False)
    Age = models.IntegerField(blank=False, null=False)
    City = models.CharField(max_length=100, blank=False, null=False)
    Country = models.CharField(max_length=100, blank=False, null=False)

    upload = models.ForeignKey(UploadStatus, on_delete=models.CASCADE, related_name='records')
    # duplicate_count = models.IntegerField(default=0)
    # is_duplicate = models.BooleanField(default=False)

    # class Meta:
        # These names MUST match what you use in bulk_create
        # constraint_names = {
        #     "person": "unique_person_case_insensitive",
        #     "phone": "unique_person_by_phone",
        # }
        
        # constraints = [
        #     # --- 1. Constraint for (Email, FirstName, LastName) ---
        #     # This replaces your first raw SQL index
        #     UniqueConstraint(
        #         Lower(Trim('Email')),
        #         name="unique_email"
        #     ),
            
        #     UniqueConstraint(
        #         Lower(Trim('Email')), 
        #         Lower(Trim('FirstName')), 
        #         Lower(Trim('LastName')),
        #         name="unique_person_case_insensitive"
        #     ),
            
        #     # --- 2. Constraint for (Email, FirstName, Phone) ---
        #     # This replaces your second raw SQL index
        #     UniqueConstraint(
        #         Lower(Trim('Email')), 
        #         Lower(Trim('FirstName')), 
        #         Lower(Trim('Phone')),
        #         name="unique_person_by_phone"
        #     ),
        # ]


    def clean(self):
        """Custom validation to ensure Age is a valid integer."""
        super().clean()
        
        # Check Age type if it exists (assuming it was passed as a Python value/string)
        if self.Age is not None:
            try:
                # Age must be convertible to an integer for the database.
                int(self.Age)
            except (ValueError, TypeError):
                # Raise ValidationError if Age is not convertible to int.
                raise ValidationError({'Age': 'Age must be a whole number.'})

    # def save(self, *args, **kwargs):
    #     try:
    #         # First, try to find an existing record that is a duplicate
    #         existing_record = Record.objects.get(
    #             # Use __iexact for case-insensitive match on the stripped value
    #             FirstName__iexact=self.FirstName.strip(), 
    #             LastName__iexact=self.LastName.strip(),
    #             Email__iexact=self.Email.strip()
    #         )
    #         print("inside save methodddddddddddddddddddddd")
            
    #         # If a duplicate is found, update the existing one and return
    #         existing_record.duplicate_count = existing_record.duplicate_count + 1
    #         existing_record.save()
    #         return # Skip inserting the new record

    #     except Record.DoesNotExist:
    #         # If no duplicate is found, proceed with the original insert
    #         super().save(*args, **kwargs)


    def __str__(self):
        return f"{self.FirstName} {self.LastName} ({self.Email})"