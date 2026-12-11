from django.apps import AppConfig
from django.db.models.signals import post_migrate


def enable_row_level_security(using="default", **kwargs):
    """
    On PostgreSQL (e.g. Supabase), turn on Row Level Security for every table
    in the public schema. Supabase exposes public tables through its REST API;
    with RLS on and no policies, that API cannot read or write them. Django
    itself connects as the table owner and is not affected.
    """
    from django.db import connections

    connection = connections[using]
    if connection.vendor != "postgresql":
        return
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT tablename FROM pg_tables "
            "WHERE schemaname = 'public' AND NOT rowsecurity"
        )
        for (table,) in cursor.fetchall():
            cursor.execute(
                f"ALTER TABLE public.{connection.ops.quote_name(table)} "
                "ENABLE ROW LEVEL SECURITY"
            )


class ListingsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "listings"
    verbose_name = "Real estate listings"

    def ready(self):
        # Runs after every `migrate` (once per app); cheap and idempotent.
        post_migrate.connect(enable_row_level_security, dispatch_uid="listings_rls")
