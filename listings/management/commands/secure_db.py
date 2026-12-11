from django.core.management.base import BaseCommand

from listings.apps import enable_row_level_security


class Command(BaseCommand):
    help = "Enable Row Level Security on all public PostgreSQL tables (Supabase)."

    def handle(self, *args, **options):
        enable_row_level_security()
        self.stdout.write(self.style.SUCCESS("Row Level Security enabled (PostgreSQL only)."))
