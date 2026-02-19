from django.db import models
from django.conf import settings


class SiteVisit(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, 
                            null=True, blank=True, related_name='visits')
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    path = models.CharField(max_length=500)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['-timestamp']),
        ]

    def __str__(self):
        return f"Visit at {self.timestamp}"


class SearchQuery(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, 
                            null=True, blank=True, related_name='searches')
    query = models.CharField(max_length=500)
    price_min = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    price_max = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    location = models.CharField(max_length=255, blank=True)
    house_type = models.CharField(max_length=50, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['-timestamp']),
            models.Index(fields=['price_min', 'price_max']),
        ]

    def __str__(self):
        return f"Search: {self.query} at {self.timestamp}"


class PropertyView(models.Model):
    """Track when a user views a property - powers recently viewed."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='property_views')
    house = models.ForeignKey('houses.House', on_delete=models.CASCADE, related_name='views')
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']
        indexes = [models.Index(fields=['-timestamp']), models.Index(fields=['user', '-timestamp'])]

    def __str__(self):
        return f"{self.user.email} viewed {self.house.title}"


class ContactActivity(models.Model):
    """Log when a user contacts an agent about a listing."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='contact_activities')
    house = models.ForeignKey('houses.House', on_delete=models.CASCADE, related_name='contact_activities')
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.user.email} contacted re {self.house.title}"


class SavedSearch(models.Model):
    """User-saved search with a name for quick re-run."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='saved_searches')
    name = models.CharField(max_length=255)
    query = models.CharField(max_length=500, blank=True)
    location = models.CharField(max_length=255, blank=True)
    house_type = models.CharField(max_length=50, blank=True)
    listing_type = models.CharField(max_length=20, blank=True)
    price_min = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    price_max = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} ({self.user.email})"


class Activity(models.Model):
    """Generic activity tracking for user actions."""
    ACTIVITY_TYPES = [
        ('profile_view', 'Profile View'),
        ('listing_view', 'Listing View'),
        ('listing_like', 'Listing Like'),
        ('listing_unlike', 'Listing Unlike'),
        ('search_performed', 'Search Performed'),
        ('message_sent', 'Message Sent'),
        ('conversation_started', 'Conversation Started'),
        ('listing_created', 'Listing Created'),
        ('profile_updated', 'Profile Updated'),
    ]
    TARGET_TYPES = [
        ('user', 'User'),
        ('listing', 'Listing'),
        ('search', 'Search'),
        ('message', 'Message'),
    ]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='activities')
    activity_type = models.CharField(max_length=50, choices=ACTIVITY_TYPES)
    target_id = models.IntegerField(help_text="ID of the target (user, listing, etc.)")
    target_type = models.CharField(max_length=20, choices=TARGET_TYPES)
    metadata = models.JSONField(default=dict, blank=True, help_text="Additional data (title, price, location, etc.)")
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']
        indexes = [models.Index(fields=['user', '-timestamp']), models.Index(fields=['activity_type', '-timestamp'])]

    def __str__(self):
        return f"{self.user.email} - {self.activity_type} - {self.target_type}:{self.target_id}"


class SiteSettings(models.Model):
    PHONE_VISIBILITY_ALWAYS = 'always'
    PHONE_VISIBILITY_AUTHENTICATED = 'authenticated'
    PHONE_VISIBILITY_HIDDEN = 'hidden'
    PHONE_VISIBILITY_CHOICES = [
        (PHONE_VISIBILITY_ALWAYS, 'Display Always - Visible to all users including unauthenticated'),
        (PHONE_VISIBILITY_AUTHENTICATED, 'Authenticated Only - Visible only to logged-in users'),
        (PHONE_VISIBILITY_HIDDEN, 'Hide Completely - Never displayed, contact via messaging only'),
    ]
    
    site_name = models.CharField(max_length=255, default='HouseFinder')
    site_logo = models.ImageField(upload_to='site/', null=True, blank=True)
    delete_account_days = models.IntegerField(default=7)
    phone_visibility_global = models.CharField(
        max_length=20,
        choices=PHONE_VISIBILITY_CHOICES,
        default=PHONE_VISIBILITY_AUTHENTICATED,
        help_text='Global setting for phone number visibility on listings'
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'Site Settings'

    def __str__(self):
        return f"Site Settings - {self.site_name}"

    @classmethod
    def get_settings(cls):
        settings, created = cls.objects.get_or_create(pk=1)
        return settings
