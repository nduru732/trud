from django.contrib import admin
from .models import SiteVisit, SearchQuery, SiteSettings


@admin.register(SiteVisit)
class SiteVisitAdmin(admin.ModelAdmin):
    list_display = ['user', 'ip_address', 'path', 'timestamp']
    list_filter = ['timestamp']
    search_fields = ['user__email', 'ip_address', 'path']
    readonly_fields = ['timestamp']


@admin.register(SearchQuery)
class SearchQueryAdmin(admin.ModelAdmin):
    list_display = ['user', 'query', 'price_min', 'price_max', 'location', 'house_type', 'timestamp']
    list_filter = ['house_type', 'timestamp']
    search_fields = ['user__email', 'query', 'location']
    readonly_fields = ['timestamp']


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    list_display = ['site_name', 'phone_visibility_global', 'delete_account_days', 'updated_at']
    readonly_fields = ['updated_at']
    
    fieldsets = (
        ('Site Information', {
            'fields': ('site_name', 'site_logo')
        }),
        ('Phone Number Visibility Control', {
            'fields': ('phone_visibility_global',),
            'description': 'Control how phone numbers are displayed on property listings globally. This setting can be overridden per listing.',
        }),
        ('Account Management', {
            'fields': ('delete_account_days',)
        }),
        ('Timestamps', {
            'fields': ('updated_at',)
        }),
    )
    
    def has_add_permission(self, request):
        # Only allow one instance
        return not SiteSettings.objects.exists()
    
    def has_delete_permission(self, request, obj=None):
        # Don't allow deletion
        return False
