from django.core.management.base import BaseCommand
from django.contrib.auth.hashers import make_password
from investments.models import UserAccount


class Command(BaseCommand):
    help = "Sets password to 'Pass@123' for all seeded demo accounts in MySQL."

    def handle(self, *args, **options):
        hashed = make_password("Pass@123")
        updated = UserAccount.objects.all().update(password_hash=hashed)
        self.stdout.write(self.style.SUCCESS(f"Updated {updated} user passwords to 'Pass@123'."))
