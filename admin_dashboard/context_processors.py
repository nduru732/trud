from houses.models import House, HouseDeleteRequest
from .models import AdminNotification


def dashboard_context(request):
    """Inject dashboard-related variables into all templates."""
    if request.user.is_authenticated and getattr(request.user, 'is_staff', False):
        pending_listings = House.objects.filter(status='pending').count()
        unread_notifications = AdminNotification.objects.filter(
            target_user=request.user, is_read=False
        ).count()
        pending_delete_requests = HouseDeleteRequest.objects.filter(status='pending').count()
        from django.contrib.auth import get_user_model
        User = get_user_model()
        pending_verification = User.objects.filter(is_verified=False).count()
        return {
            'pending_listings': pending_listings,
            'unread_notifications': unread_notifications,
            'pending_verification': pending_verification,
            'pending_delete_requests': pending_delete_requests,
        }
    return {
        'pending_listings': 0,
        'unread_notifications': 0,
        'pending_verification': 0,
        'pending_delete_requests': 0,
    }
