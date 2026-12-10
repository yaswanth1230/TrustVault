from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("audit", "0003_audit_integrity"),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
                CREATE TRIGGER audit_prevent_update
                BEFORE UPDATE ON audit_auditlog
                BEGIN
                    SELECT RAISE(ABORT, 'Audit records cannot be updated');
                END;
            """,
            reverse_sql="DROP TRIGGER IF EXISTS audit_prevent_update;"
        ),
        migrations.RunSQL(
            sql="""
                CREATE TRIGGER audit_prevent_delete
                BEFORE DELETE ON audit_auditlog
                BEGIN
                    SELECT RAISE(ABORT, 'Audit records cannot be deleted');
                END;
            """,
            reverse_sql="DROP TRIGGER IF EXISTS audit_prevent_delete;"
        ),
        migrations.RunSQL(
            sql="""
                CREATE TRIGGER audit_validate_insert
                BEFORE INSERT ON audit_auditlog
                WHEN
                    LENGTH(NEW.entry_hash) != 64
                    OR NEW.previous_hash != COALESCE(
                        (
                            SELECT entry_hash
                            FROM audit_auditlog
                            ORDER BY id DESC
                            LIMIT 1
                        ),
                        '0000000000000000000000000000000000000000000000000000000000000000'
                    )
                    OR EXISTS (
                        SELECT 1 FROM audit_auditlog
                        WHERE id = NEW.id
                    )
                BEGIN
                    SELECT RAISE(ABORT, 'Invalid audit chain');
                END;
            """,
            reverse_sql="DROP TRIGGER IF EXISTS audit_validate_insert;"
        ),
    ]
