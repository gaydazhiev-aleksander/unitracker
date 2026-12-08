from django.core.management.base import BaseCommand

from applications.tasks import send_deadline_reminders


class Command(BaseCommand):
    help = 'Creates deadline reminder notifications for applications due in 7, 3 or 1 days.'

    def handle(self, *args, **options):
        count = send_deadline_reminders()
        self.stdout.write(self.style.SUCCESS(f'{count} reminder(s) created.'))