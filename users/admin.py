from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['email', 'name', 'account_type', 'phone_number', 'is_landlord', 'is_verified', 'is_admin_pro', 'created_at']
    list_filter = ['account_type', 'is_landlord', 'is_verified', 'is_admin_pro', 'is_staff', 'is_superuser']
    search_fields = ['email', 'name', 'phone_number', 'organisation_name']
    ordering = ['-created_at']
    actions = ['bulk_verify', 'bulk_unverify']

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal Info', {'fields': ('name', 'phone_number', 'profile_picture', 'bio', 'account_type')}),
        ('Location (optional)', {'fields': ('formatted_address', 'place_id', 'locality', 'city', 'state', 'country', 'pinned_location_lat', 'pinned_location_lng')}),
        ('Organisation (if account_type=organisation)', {'fields': ('organisation_name', 'registration_number', 'website', 'business_email')}),
        ('Permissions', {'fields': ('is_landlord', 'is_verified', 'is_admin_pro', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined', 'delete_requested_at')}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'phone_number', 'name', 'password1', 'password2', 'account_type', 'is_landlord', 'is_verified'),
        }),
    )

    @admin.action(description='Verify selected users')
    def bulk_verify(self, request, queryset):
        updated = queryset.update(is_verified=True)
        self.message_user(request, f'{updated} user(s) marked as verified.')

    @admin.action(description='Revoke verification for selected users')
    def bulk_unverify(self, request, queryset):
        updated = queryset.update(is_verified=False)
        self.message_user(request, f'Verification revoked for {updated} user(s).')
