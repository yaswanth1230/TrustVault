from django.db import migrations


class SQLiteMigration(migrations.Migration):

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


def create_protection(apps, schema_editor):
    if schema_editor.connection.vendor == "sqlite":
        for operation in SQLiteMigration.operations:
            schema_editor.execute(operation.sql)

    elif schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("""
            CREATE FUNCTION audit_prevent_mutation()
            RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'Audit records cannot be modified';
            END;
            $$ LANGUAGE plpgsql;
        """)

        schema_editor.execute("""
            CREATE TRIGGER audit_prevent_mutation
            BEFORE UPDATE OR DELETE OR TRUNCATE
            ON audit_auditlog
            FOR EACH STATEMENT
            EXECUTE FUNCTION audit_prevent_mutation();
        """)

        schema_editor.execute("""
            CREATE FUNCTION audit_validate_chain()
            RETURNS trigger AS $$
            BEGIN
                PERFORM pg_advisory_xact_lock(82736401);

                IF LENGTH(NEW.entry_hash) != 64
                   OR NEW.previous_hash != COALESCE(
                       (SELECT entry_hash
                        FROM audit_auditlog
                        ORDER BY id DESC LIMIT 1),
                       REPEAT('0', 64)
                   )
                   OR EXISTS (
                       SELECT 1 FROM audit_auditlog
                       WHERE id >= NEW.id
                   )
                THEN
                    RAISE EXCEPTION 'Invalid audit chain';
                END IF;

                RETURN NEW;
            END;
            $$ LANGUAGE plpgsql;
        """)

        schema_editor.execute("""
            CREATE TRIGGER audit_validate_insert
            BEFORE INSERT ON audit_auditlog
            FOR EACH ROW
            EXECUTE FUNCTION audit_validate_chain();
        """)
    else:
        raise RuntimeError("Unsupported audit database")


def remove_protection(apps, schema_editor):
    if schema_editor.connection.vendor == "sqlite":
        for operation in reversed(SQLiteMigration.operations):
            schema_editor.execute(operation.reverse_sql)

    elif schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(
            "DROP TRIGGER IF EXISTS audit_validate_insert ON audit_auditlog"
        )
        schema_editor.execute(
            "DROP TRIGGER IF EXISTS audit_prevent_mutation ON audit_auditlog"
        )
        schema_editor.execute(
            "DROP FUNCTION IF EXISTS audit_validate_chain()"
        )
        schema_editor.execute(
            "DROP FUNCTION IF EXISTS audit_prevent_mutation()"
        )


class Migration(migrations.Migration):
    dependencies = SQLiteMigration.dependencies

    operations = [
        migrations.RunPython(
            create_protection,
            remove_protection
        ),
    ]
