from rest_framework import serializers
from django.contrib.auth import get_user_model

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    delete_scheduled_date = serializers.ReadOnlyField()
    can_list_houses = serializers.ReadOnlyField()
    phone_number = serializers.CharField(max_length=20, required=False, allow_blank=True, allow_null=True)
    bio = serializers.CharField(required=False, allow_blank=True)
    locality = serializers.CharField(max_length=255, required=False, allow_blank=True)
    pinned_location_lat = serializers.DecimalField(max_digits=9, decimal_places=6, required=False, allow_null=True)
    pinned_location_lng = serializers.DecimalField(max_digits=9, decimal_places=6, required=False, allow_null=True)
    profile_picture = serializers.ImageField(required=False, allow_null=True)
    account_type = serializers.ChoiceField(choices=User.ACCOUNT_TYPE_CHOICES, default=User.ACCOUNT_TYPE_PERSONAL)
    organisation_name = serializers.CharField(required=False, allow_blank=True)
    registration_number = serializers.CharField(required=False, allow_blank=True)
    website = serializers.URLField(required=False, allow_blank=True)
    business_email = serializers.EmailField(required=False, allow_blank=True)
    formatted_address = serializers.CharField(required=False, allow_blank=True)
    place_id = serializers.CharField(required=False, allow_blank=True)
    city = serializers.CharField(required=False, allow_blank=True)
    state = serializers.CharField(required=False, allow_blank=True)
    country = serializers.CharField(required=False, allow_blank=True)

    class Meta:
        model = User
        fields = [
            'id', 'email', 'phone_number', 'name', 'account_type', 'is_landlord', 'is_verified',
            'is_admin_pro', 'profile_picture', 'bio',
            'pinned_location_lat', 'pinned_location_lng', 'locality',
            'formatted_address', 'place_id', 'city', 'state', 'country',
            'organisation_name', 'registration_number', 'website', 'business_email',
            'delete_requested_at', 'delete_scheduled_date', 'can_list_houses', 'created_at',
        ]
        read_only_fields = ['id', 'created_at', 'is_verified', 'is_admin_pro']


class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    phone_number = serializers.CharField(max_length=20, required=False, allow_blank=True, allow_null=True)
    pinned_location_lat = serializers.DecimalField(max_digits=9, decimal_places=6, required=False, allow_null=True)
    pinned_location_lng = serializers.DecimalField(max_digits=9, decimal_places=6, required=False, allow_null=True)
    locality = serializers.CharField(max_length=255, required=False, allow_blank=True)
    profile_picture = serializers.ImageField(required=False, allow_null=True)

    class Meta:
        model = User
        fields = ['email', 'password', 'phone_number', 'name', 'is_landlord', 
                 'profile_picture', 'bio', 'pinned_location_lat', 'pinned_location_lng', 'locality']

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User.objects.create_user(password=password, **validated_data)
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
