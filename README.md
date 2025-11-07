# DataQualityProjectLite

DataQualityProjectLite is a lightweight Django application that ingests CSV uploads, validates incoming rows, detects duplicates with configurable rules, and surfaces processing metrics through a simple dashboard.

---

## Features
- **CSV Upload Pipeline** – processes files asynchronously, cleaning and validating each record.
- **Duplicate Detection** – database-level trigger checks three patterns (email+name, phone+name, email-only) and increments a duplicate counter without storing duplicate rows.
- **Upload Metrics Dashboard** – shows totals, uniques, skips, duplicates, and processing status in real time.
- **Detailed Record View** – inspect validated records for a specific upload.
- **REST API-ready** – Django REST Framework is installed for future integrations.

---

## Tech Stack
- Python 3.10+
- Django 5.2
- PostgreSQL 13+
- Pandas for CSV parsing

---

## Prerequisites
1. Python 3.10 or newer (`python --version`)
2. PostgreSQL server running locally
3. (Optional) PowerShell or Bash for running scripts

Database defaults (from `settings.py`):
- Host: `127.0.0.1`
- Database: `data_ingestions`
- User: `postgres`
- Password: `root`

Create the database and ensure the user has privileges:

```sql
CREATE DATABASE data_ingestions;
CREATE USER postgres WITH PASSWORD 'root'; -- skip if the user already exists
GRANT ALL PRIVILEGES ON DATABASE data_ingestions TO postgres;
```

> Update environment variables or `DataQualityProjectLite/settings.py` if you prefer different credentials.

---

## Local Setup

### 1. Clone and enter the project directory
```bash
git clone <repo-url> DataQualityProjectLite
cd DataQualityProjectLite
```

### 2. Create and activate a virtual environment
```bash
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux
```

### 3. Install dependencies
```bash
pip install --upgrade pip
pip install Django==5.2.8 djangorestframework pandas psycopg2
```

### 4. Apply migrations (includes duplicate-count trigger)
```bash
python manage.py migrate
```

> The migration `0003_duplicate_trigger` creates a PostgreSQL trigger that increments `duplicate_count` instead of inserting duplicate rows. Reapply with `python manage.py migrate data_ingestion 0003` if you need to recreate it.

### 5. Create a superuser (for Django admin)
```bash
python manage.py createsuperuser
```

### 6. Run the development server
```bash
python manage.py runserver
```

Visit http://127.0.0.1:8000 to access the dashboard.

---

## Usage Notes
- Upload CSV files via the UI; the job runs in a background thread (`start_csv_job`).
- Duplicate rows are not stored — the trigger increments the existing row’s `duplicate_count`. The “Duplicate Records” metric reflects this total.
- `duplicate_details.html` displays only persisted records; duplicates won’t appear as separate rows.
- Adjust duplicate rules in `data_ingestion/migrations/0003_duplicate_trigger.py` if your matching logic changes.

---

