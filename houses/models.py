from django.db import models
from django.conf import settings


class House(models.Model):
    HOUSE_TYPES = [
        ('apartment', 'Apartment'),
        ('house', 'House'),
        ('condo', 'Condo'),
        ('studio', 'Studio'),
        ('villa', 'Villa'),
        ('townhouse', 'Townhouse'),
        ('commercial', 'Commercial'),
        ('land', 'Land'),
    ]
    LISTING_TYPES = [
        ('sale', 'Sale'),
        ('rent', 'Rent'),
        ('lease', 'Lease'),
    ]
    STATUS_PENDING = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'
    STATUS_ACTIVE = 'active'
    STATUS_INACTIVE = 'inactive'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_REJECTED, 'Rejected'),
        (STATUS_ACTIVE, 'Active'),
        (STATUS_INACTIVE, 'Inactive'),
    ]

    # Basic info
    title = models.CharField(max_length=255)
    description = models.TextField()
    house_type = models.CharField(max_length=50, choices=HOUSE_TYPES)
    listing_type = models.CharField(max_length=20, choices=LISTING_TYPES, default='rent')
    price = models.DecimalField(max_digits=10, decimal_places=2)
    price_negotiable = models.BooleanField(default=False)
    
    # Location (Google Maps)
    location = models.CharField(max_length=255)
    locality = models.CharField(max_length=255, blank=True)
    address = models.CharField(max_length=255, blank=True)
    formatted_address = models.CharField(max_length=500, blank=True)
    place_id = models.CharField(max_length=255, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    
    # Property details
    bedrooms = models.IntegerField(default=1)
    bathrooms = models.IntegerField(default=1)
    area = models.IntegerField(default=0, help_text="Area in sq m")
    year_built = models.IntegerField(null=True, blank=True)
    parking_spaces = models.IntegerField(default=0)
    furnished = models.BooleanField(default=False)
    features = models.JSONField(default=list, blank=True, help_text="List of feature strings")
    
    # Contact (optional, fallback to profile)
    contact_name = models.CharField(max_length=255, blank=True)
    landlord_name = models.CharField(max_length=255, blank=True)
    landlord_phone = models.CharField(max_length=20, blank=True)
    landlord_email = models.EmailField(blank=True)
    whatsapp_number = models.CharField(max_length=20, blank=True)
    # Matched contact user (auto-matched by phone number)
    matched_contact_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='contact_listings',
        help_text="User profile automatically matched by phone number"
    )
    # Phone visibility control (admin can toggle)
    show_phone_publicly = models.BooleanField(
        default=True,
        help_text="Admin control: Show phone number publicly on listing"
    )
    
    # Workflow status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    rejection_reason = models.TextField(blank=True)
    is_available = models.BooleanField(default=True)
    is_approved = models.BooleanField(default=False)  # kept for backward compatibility
    
    # Relations
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='houses')
    likes = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='liked_houses', blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

    @property
    def likes_count(self):
        return self.likes.count()

    class Meta:
        ordering = ['-created_at']


class HouseImage(models.Model):
    house = models.ForeignKey(House, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='houses/')
    order = models.IntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'uploaded_at']

    def __str__(self):
        return f"Image for {self.house.title}"


class HouseDeleteRequest(models.Model):
    house = models.ForeignKey(House, on_delete=models.CASCADE, related_name='delete_requests')
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=[
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ], default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    processed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, 
                                     null=True, blank=True, related_name='processed_delete_requests')

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Delete request for {self.house.title} by {self.requested_by.email}"


class Message(models.Model):
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_messages')
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='received_messages')
    house = models.ForeignKey(House, on_delete=models.CASCADE, related_name='messages', null=True, blank=True)
    content = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Message from {self.sender.email} to {self.recipient.email}"
