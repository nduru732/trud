from rest_framework import serializers
from .models import House, HouseImage, HouseDeleteRequest, Message
from users.serializers import UserSerializer


class HouseImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = HouseImage
        fields = ['id', 'image', 'order', 'uploaded_at']


class HouseSerializer(serializers.ModelSerializer):
    images = HouseImageSerializer(many=True, read_only=True)
    owner = UserSerializer(read_only=True)
    matched_contact_user = UserSerializer(read_only=True)
    likes_count = serializers.ReadOnlyField()
    is_liked = serializers.SerializerMethodField()
    owner_email = serializers.ReadOnlyField(source='owner.email')
    city = serializers.CharField(source='location', read_only=True)
    views_count = serializers.SerializerMethodField()
    inquiries_count = serializers.SerializerMethodField()
    landlord_phone = serializers.SerializerMethodField()

    class Meta:
        model = House
        fields = ['id', 'title', 'description', 'house_type', 'listing_type', 'price', 'location',
                 'locality', 'city', 'address', 'latitude', 'longitude',
                 'bedrooms', 'bathrooms', 'area',
                 'landlord_name', 'landlord_phone', 'landlord_email',
                 'matched_contact_user', 'show_phone_publicly',
                 'status', 'rejection_reason', 'is_available', 'is_approved', 'owner', 'owner_email',
                 'images', 'likes_count', 'is_liked', 'views_count', 'inquiries_count',
                 'created_at', 'updated_at']
        read_only_fields = ['id', 'owner', 'is_approved', 'created_at', 'updated_at']

    def get_is_liked(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.likes.filter(id=request.user.id).exists()
        return False

    def get_views_count(self, obj):
        return getattr(obj, 'views_count_value', obj.views.count())

    def get_inquiries_count(self, obj):
        return getattr(obj, 'inquiries_count_value', obj.contact_activities.count())

    def get_landlord_phone(self, obj):
        request = self.context.get('request')
        
        # Check global site settings first
        from analytics.models import SiteSettings
        site_settings = SiteSettings.get_settings()
        
        # If listing-specific override is False, hide it
        if not obj.show_phone_publicly:
            return None
        
        # Apply global visibility rules
        if site_settings.phone_visibility_global == SiteSettings.PHONE_VISIBILITY_HIDDEN:
            return None
        elif site_settings.phone_visibility_global == SiteSettings.PHONE_VISIBILITY_AUTHENTICATED:
            # Only show to authenticated users
            if not request or not request.user.is_authenticated:
                return None
        
        # If we get here, phone should be visible
        return obj.landlord_phone


class HouseCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = House
        fields = [
            'title', 'description', 'house_type', 'listing_type', 'price', 'price_negotiable',
            'location', 'locality', 'address', 'formatted_address', 'place_id',
            'latitude', 'longitude', 'city', 'state', 'country',
            'bedrooms', 'bathrooms', 'area', 'year_built', 'parking_spaces', 'furnished', 'features',
            'contact_name', 'landlord_name', 'landlord_phone', 'landlord_email', 'whatsapp_number',
            'show_phone_publicly', 'is_available',
        ]
        extra_kwargs = {
            'location': {'required': True},
            'locality': {'required': False},
            'listing_type': {'default': 'rent'},
            'price_negotiable': {'default': False},
            'features': {'required': False},
            'show_phone_publicly': {'default': True},
        }

    def create(self, validated_data):
        # Extract is_approved if passed (for admin or verified users)
        is_approved = validated_data.pop('is_approved', False)
        house = House.objects.create(**validated_data, is_approved=is_approved)
        return house


class HouseDeleteRequestSerializer(serializers.ModelSerializer):
    house = HouseSerializer(read_only=True)
    requested_by = UserSerializer(read_only=True)
    processed_by = UserSerializer(read_only=True)

    class Meta:
        model = HouseDeleteRequest
        fields = ['id', 'house', 'requested_by', 'reason', 'status', 
                 'created_at', 'processed_at', 'processed_by']


class MessageSerializer(serializers.ModelSerializer):
    sender = UserSerializer(read_only=True)
    recipient = UserSerializer(read_only=True)
    house = HouseSerializer(read_only=True)

    class Meta:
        model = Message
        fields = ['id', 'sender', 'recipient', 'house', 'content', 'is_read', 'created_at']
        read_only_fields = ['id', 'sender', 'created_at']


class MessageCreateSerializer(serializers.Serializer):
    recipient_id = serializers.IntegerField(required=False)
    house_id = serializers.IntegerField(required=False)
    phone_number = serializers.CharField(required=False)
    content = serializers.CharField()
    
    def validate(self, data):
        if not data.get('recipient_id') and not data.get('house_id') and not data.get('phone_number'):
            raise serializers.ValidationError("Either recipient_id, house_id, or phone_number must be provided")
        return data