import pandas as pd
import os
import threading
from django.utils import timezone
from django.db import transaction, connection, IntegrityError
from django.core.exceptions import ValidationError # Used to catch model errors
from .models import UploadStatus, Record
from django.db.models import F
MAX_FAILURE_LEN = 500

def validate_and_create_record(status, row):
    """
    Attempts to validate and create a Record instance.
    Returns (Record object, None) or (None, reason).
    """
    
    # --- 1. Data Cleaning and Type Conversion ---
    # Convert Age field from CSV to proper type before model validation
    age = row.get('Age')
    if pd.isna(age):
        row['Age'] = None
    else:
        try:
            # Attempt floating point conversion first to handle CSV formatting, then cast to int
            row['Age'] = int(float(age)) 
        except (ValueError, TypeError):
            # If standard Python conversion fails, keep the original raw value 
            # so the model's clean() method can raise the appropriate error.
            pass 

   
    
    # 3. Model Validation (Triggers all model-level rules, including EmailField regex and custom clean())
    try:

        # 2. Instantiate Record object (before key normalization)
        # Note: Use original case/unstripped values here for debugging integrity
        record_instance = Record(
            upload=status,
            FirstName=str(row.get('FirstName', '')),
            LastName=str(row.get('LastName', '')),
            Email=str(row.get('Email', '')),
            Phone=row.get('Phone'),
            Age=row.get('Age'),
            City=row.get('City'),
            Country=row.get('Country')
        )
        # full_clean() executes all validators defined on the model
        record_instance.full_clean()
        
    except ValidationError as e:
        # Capture the specific validation error details
        first_error_key = list(e.message_dict.keys())[0]
        first_error_message = e.message_dict[first_error_key][0]
        return None, f"Validation failed on '{first_error_key}': {first_error_message}"
    
    # 4. Normalization (Applied AFTER validation passes, but BEFORE insertion)
    record_instance.Email = record_instance.Email.strip()
    record_instance.FirstName = record_instance.FirstName.strip()
    record_instance.LastName = record_instance.LastName.strip()

    return record_instance, None


def process_csv_job(upload_id, file_path):
    """
    Processes the CSV file, handles data cleaning, validation, 
    bulk insertion, and duplicate detection within this isolated job.
    """
    status = UploadStatus.objects.get(pk=upload_id)
    
    try:
        connection.connect() 
        
        status.status = 'PROCESSING'
        print("status.status----------", status.status)
        status.start_processing_time = timezone.now()
        status.save()

        # 1. Read and Clean Column Names (Job's responsibility)
        df = pd.read_csv(file_path)
        df.columns = [col.strip().replace(' ', '') for col in df.columns]
        status.total_records = df.shape[0]

        # ADD THIS: Validate required columns exist
        required_columns = ['FirstName', 'LastName', 'Email', 'Phone', 'Age', 'City', 'Country']
        actual_columns = df.columns.tolist()
        missing_columns = [col for col in required_columns if col not in actual_columns]

        if missing_columns:
            status.failure_cause = "Invalid column names. Please rename column names and upload again"
            status.status = 'FAILED'
            status.end_processing_time = timezone.now()
            status.save()
            if os.path.exists(file_path):
                os.remove(file_path)
            connection.close()
            return

        # 2. Setup Tracking
        # existing_keys = set(Record.objects.all().values_list('Email', 'FirstName', 'LastName').distinct())
        records_to_insert = []
        # duplicate_count_count = 0
        skipped_records_count = 0

        with transaction.atomic():
            for index, row in df.iterrows():
                
                # --- A. Validation (Delegated to Model) ---
                new_record, validation_reason = validate_and_create_record(status, row.to_dict())
                
                if new_record is None:
                    print("new_record-------------", new_record)
                    # Record is invalid, skip it and log the count
                    skipped_records_count += 1
                    print(f"Skipped row {index+1}: {validation_reason}")
                    continue
                
                # --- B. Duplicate Detection ---
                # key_tuple = (new_record.Email.lower(), new_record.FirstName.lower(), new_record.LastName.lower())

                # if key_tuple in existing_keys:
                #     new_record.is_duplicate = True
                #     # duplicate_count_count += 1
                # else:
                #     new_record.is_duplicate = False
                #     existing_keys.add(key_tuple)

                records_to_insert.append(new_record)
            print("records_to_insert-----------", records_to_insert)
            # Get the names from the model's Meta
            # constraint_names = Record.Meta.constraint_names
            # 3. Bulk Insertion
            # Rely on DB trigger to increment duplicate_count and skip inserting duplicates
            Record.objects.bulk_create(
                records_to_insert,
                batch_size=500,
                ignore_conflicts=True,
            )
            # Record.objects.bulk_create(records_to_insert, update_conflicts=True,update_fields=['duplicate_count'],constraint_names=['unique_person_email_idx','unique_person_phone_idx'], batch_size=500)

        # 4. Final Status Update
        # status.refresh_from_db()
        status.refresh_from_db(fields=['duplicate_count'])
        status.skipped_records = skipped_records_count 
        # status.duplicate_count = duplicate_count_count
        # status.unique_records = status.total_records - skipped_records_count - duplicate_count_count

        status.status = 'COMPLETED'
        status.end_processing_time = timezone.now()
        
    except Exception as e:
        # Capture error cause
        error_message = f"Processing error: {type(e).__name__} - {str(e)}"
        status.failure_cause = error_message[:MAX_FAILURE_LEN]
        status.status = 'FAILED'
        status.end_processing_time = timezone.now()
        
    finally:
        status.save()
        if os.path.exists(file_path):
            os.remove(file_path)
        connection.close()

def start_csv_job(upload_id, file_path):
    """Initializes the processing job in a new thread (replaces Celery)."""
    thread = threading.Thread(target=process_csv_job, args=(upload_id, file_path))
    thread.start()