import time

from django.core.management.base import BaseCommand
from django.db import OperationalError, connections


class Command(BaseCommand):
    def handle(self, *args, **kwargs):
        while True:
            try:
                connections["default"].ensure_connection()
            except OperationalError:
                self.stdout.write("Database unavailable, waiting...")
                time.sleep(3)
            else:
                break

        self.stdout.write(self.style.SUCCESS("Database available!"))
