from django.core.management.base import BaseCommand
from django.utils import timezone
from django.conf import settings
from datetime import timedelta
from users.models import User


class Command(BaseCommand):
    help = 'Delete accounts that have been scheduled for deletion'

    def handle(self, *args, **options):
        delete_days = getattr(settings, 'DELETE_ACCOUNT_DAYS', 7)
        cutoff_date = timezone.now() - timedelta(days=delete_days)
        
        users_to_delete = User.objects.filter(
            delete_requested_at__lte=cutoff_date
        )
        
        count = users_to_delete.count()
        
        for user in users_to_delete:
            self.stdout.write(f'Deleting user: {user.email}')
            user.delete()
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully deleted {count} accounts')
        )
