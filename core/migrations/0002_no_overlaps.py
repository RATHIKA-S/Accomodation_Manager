"""PostgreSQL enforces the date invariant even for writes outside the API."""

from django.db import migrations


def install(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
        for field in ("bed", "resident"):
            schema_editor.execute(f"""
                ALTER TABLE core_stay ADD CONSTRAINT no_overlap_{field}
                EXCLUDE USING gist (
                    {field}_id WITH =,
                    daterange(start, "end", '[)') WITH &&
                ) WHERE (state <> 'Cancelled')
            """)


def uninstall(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        for field in ("bed", "resident"):
            schema_editor.execute(
                f"ALTER TABLE core_stay DROP CONSTRAINT no_overlap_{field}"
            )


class Migration(migrations.Migration):
    dependencies = [("core", "0001_initial")]
    operations = [migrations.RunPython(install, uninstall)]
