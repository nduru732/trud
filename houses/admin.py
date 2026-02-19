from django.contrib import admin
from .models import House, HouseImage, HouseDeleteRequest, Message


class HouseImageInline(admin.TabularInline):
    model = HouseImage
    extra = 1


@admin.register(House)
class HouseAdmin(admin.ModelAdmin):
    list_display = ['title', 'house_type', 'listing_type', 'price', 'location', 'owner', 'matched_contact_user', 'show_phone_publicly', 'status', 'is_available', 'is_approved', 'created_at']
    list_filter = ['status', 'house_type', 'listing_type', 'is_available', 'is_approved', 'show_phone_publicly', 'created_at']
    search_fields = ['title', 'location', 'locality', 'owner__email', 'landlord_phone', 'matched_contact_user__email']
    inlines = [HouseImageInline]
    readonly_fields = ['created_at', 'updated_at', 'matched_contact_user']
    actions = ['bulk_approve', 'bulk_reject', 'show_phone_publicly_action', 'hide_phone_publicly_action']

    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'description', 'house_type', 'listing_type', 'price', 'price_negotiable')
        }),
        ('Location', {
            'fields': ('location', 'locality', 'formatted_address', 'place_id', 'latitude', 'longitude', 'city', 'state', 'country')
        }),
        ('Details', {
            'fields': ('bedrooms', 'bathrooms', 'area', 'year_built', 'parking_spaces', 'furnished', 'features')
        }),
        ('Contact', {
            'fields': ('contact_name', 'landlord_name', 'landlord_phone', 'landlord_email', 'whatsapp_number', 'matched_contact_user', 'show_phone_publicly')
        }),
        ('Status', {
            'fields': ('status', 'rejection_reason', 'is_available', 'is_approved', 'owner')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )

    @admin.action(description='Approve selected listings')
    def bulk_approve(self, request, queryset):
        updated = queryset.update(status=House.STATUS_ACTIVE, is_approved=True, rejection_reason='')
        self.message_user(request, f'{updated} listing(s) approved and set active.')

    @admin.action(description='Reject selected listings')
    def bulk_reject(self, request, queryset):
        for house in queryset:
            house.status = House.STATUS_REJECTED
            house.rejection_reason = house.rejection_reason or 'Rejected by admin'
            house.save()
        self.message_user(request, f'{queryset.count()} listing(s) rejected.')

    @admin.action(description='Show phone numbers publicly')
    def show_phone_publicly_action(self, request, queryset):
        updated = queryset.update(show_phone_publicly=True)
        self.message_user(request, f'{updated} listing(s) phone numbers are now visible publicly.')

    @admin.action(description='Hide phone numbers from public view')
    def hide_phone_publicly_action(self, request, queryset):
        updated = queryset.update(show_phone_publicly=False)
        self.message_user(request, f'{updated} listing(s) phone numbers are now hidden from public view.')


@admin.register(HouseDeleteRequest)
class HouseDeleteRequestAdmin(admin.ModelAdmin):
    list_display = ['house', 'requested_by', 'status', 'created_at', 'processed_at']
    list_filter = ['status', 'created_at']
    search_fields = ['house__title', 'requested_by__email']
    readonly_fields = ['created_at', 'processed_at']


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ['sender', 'recipient', 'house', 'is_read', 'created_at']
    list_filter = ['is_read', 'created_at']
    search_fields = ['sender__email', 'recipient__email', 'content']
    readonly_fields = ['created_at']
