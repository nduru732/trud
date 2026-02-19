from django.contrib import admin
from .models import Message


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('subject', 'sender', 'recipient', 'timestamp', 'read')
    list_filter = ('read', 'timestamp')
    search_fields = ('subject', 'body', 'sender__email', 'recipient__email')
    raw_id_fields = ('sender', 'recipient', 'parent_message')
    readonly_fields = ('timestamp',)
