from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("data_ingestion", "0001_initial"),
    ]

    operations = [
        # Create a function that increments duplicate_count for an existing row
        # matching case-insensitive Email+FirstName+LastName and cancels the insert.
        migrations.RunSQL(
            sql=r'''
            CREATE OR REPLACE FUNCTION data_ingestion_handle_duplicate_person()
            RETURNS TRIGGER AS $$
            DECLARE
                existing_id bigint;
            BEGIN
                
                -- 3) Match on Email only (case-insensitive, trimmed)
                SELECT id INTO existing_id
                FROM data_ingestion_record
                WHERE LOWER(TRIM("Email")) = LOWER(TRIM(NEW."Email"))
                LIMIT 1;

                -- 1) Match on Email + FirstName + LastName (case-insensitive, trimmed)
                IF existing_id IS NULL THEN
                    SELECT id INTO existing_id
                    FROM data_ingestion_record
                    WHERE LOWER(TRIM("Email")) = LOWER(TRIM(NEW."Email"))
                    AND LOWER(TRIM("FirstName")) = LOWER(TRIM(NEW."FirstName"))
                    AND LOWER(TRIM("LastName")) = LOWER(TRIM(NEW."LastName"))
                    LIMIT 1;
                END IF;

                IF existing_id IS NULL THEN
                    -- 2) Match on Phone + FirstName + LastName (case-insensitive, trimmed)
                    SELECT id INTO existing_id
                    FROM data_ingestion_record
                    WHERE LOWER(TRIM("Phone")) = LOWER(TRIM(NEW."Phone"))
                      AND LOWER(TRIM("FirstName")) = LOWER(TRIM(NEW."FirstName"))
                      AND LOWER(TRIM("LastName")) = LOWER(TRIM(NEW."LastName"))
                    LIMIT 1;
                END IF;



                IF existing_id IS NOT NULL THEN
                    UPDATE data_ingestion_uploadstatus
                       SET duplicate_count = duplicate_count + 1
                     WHERE id = NEW."upload_id";
                    RETURN NULL; -- cancel the insert
                END IF;

                RETURN NEW; -- proceed with normal insert
            END;
            $$ LANGUAGE plpgsql;
            ''',
            reverse_sql=r'''
            DROP FUNCTION IF EXISTS data_ingestion_handle_duplicate_person();
            ''',
        ),

        # Attach the BEFORE INSERT trigger to the table
        migrations.RunSQL(
            sql=r'''
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1
                    FROM pg_trigger
                    WHERE tgname = 'data_ingestion_record_bi_duplicate_person'
                ) THEN
                    CREATE TRIGGER data_ingestion_record_bi_duplicate_person
                    BEFORE INSERT ON data_ingestion_record
                    FOR EACH ROW
                    EXECUTE FUNCTION data_ingestion_handle_duplicate_person();
                END IF;
            END$$;
            ''',
            reverse_sql=r'''
            DROP TRIGGER IF EXISTS data_ingestion_record_bi_duplicate_person ON data_ingestion_record;
            ''',
        ),
    ]


