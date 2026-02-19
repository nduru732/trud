from django.conf import settings
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone
from datetime import timedelta


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Email is required')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_admin_pro', True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    ACCOUNT_TYPE_PERSONAL = 'personal'
    ACCOUNT_TYPE_ORGANISATION = 'organisation'
    ACCOUNT_TYPE_CHOICES = [
        (ACCOUNT_TYPE_PERSONAL, 'Personal'),
        (ACCOUNT_TYPE_ORGANISATION, 'Organisation'),
    ]

    username = None
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=20, unique=True, null=True, blank=True)
    name = models.CharField(max_length=255, help_text='Display name')
    
    # Account type: personal or organisation
    account_type = models.CharField(
        max_length=20,
        choices=ACCOUNT_TYPE_CHOICES,
        default=ACCOUNT_TYPE_PERSONAL,
    )
    # Verification: admin-only, no self-service
    is_verified = models.BooleanField(default=False)
    is_landlord = models.BooleanField(default=False)
    is_admin_pro = models.BooleanField(default=False)
    
    # Profile fields
    profile_picture = models.ImageField(upload_to='profiles/', null=True, blank=True)
    bio = models.TextField(blank=True)
    
    # Location (all optional)
    pinned_location_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    pinned_location_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    locality = models.CharField(max_length=255, blank=True)
    formatted_address = models.CharField(max_length=500, blank=True)
    place_id = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    
    # Organisation-only fields
    organisation_name = models.CharField(max_length=255, blank=True)
    registration_number = models.CharField(max_length=100, blank=True)
    website = models.URLField(blank=True)
    business_email = models.EmailField(blank=True)
    
    # Delete request
    delete_requested_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['name']

    def __str__(self):
        return self.email

    @property
    def can_list_houses(self):
        """Only verified users can list houses"""
        return self.is_verified

    @property
    def delete_scheduled_date(self):
        """Returns the date when account will be deleted"""
        if self.delete_requested_at:
            from django.conf import settings
            days = getattr(settings, 'DELETE_ACCOUNT_DAYS', 7)
            return self.delete_requested_at + timedelta(days=days)
        return None

    class Meta:
        ordering = ['-created_at']


class UserSearchQuery(models.Model):
    """Recent user search queries for quick re-search."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='user_search_queries')
    query = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['user', '-created_at'])]
