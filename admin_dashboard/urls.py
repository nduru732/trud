from django.urls import path
from . import views

app_name = 'admin_dashboard'

urlpatterns = [
    path('', views.dashboard_home, name='home'),
    path('api/metrics/', views.get_dashboard_metrics, name='metrics'),
    path('export/pdf/', views.export_dashboard_pdf, name='export_pdf'),
    path('export/csv/<str:model_type>/', views.export_csv, name='export_csv'),
    
    # User Management
    path('users/', views.users_management, name='users'),
    path('users/<int:user_id>/', views.user_detail, name='user_detail'),
    path('users/<int:user_id>/verify/', views.verify_user, name='verify_user'),
    path('users/<int:user_id>/unverify/', views.unverify_user, name='unverify_user'),
    path('users/bulk-action/', views.bulk_action_users, name='bulk_action_users'),
    
    # Listing Management
    path('listings/', views.listings_management, name='listings'),
    path('listings/<int:listing_id>/', views.listing_detail, name='listing_detail'),
    path('listings/<int:listing_id>/approve/', views.approve_listing, name='approve_listing'),
    path('listings/<int:listing_id>/reject/', views.reject_listing, name='reject_listing'),
    path('listings/bulk-action/', views.bulk_action_listings, name='bulk_action_listings'),
    
    # Delete Requests
    path('delete-requests/', views.delete_requests_view, name='delete_requests'),
    path('delete-requests/<int:request_id>/process/', views.process_delete_request, name='process_delete_request'),
    
    # Messaging
    path('inbox/', views.inbox_messages_view, name='inbox_messages'),
    
    # Analytics
    path('analytics/', views.analytics_page, name='analytics'),
    path('analytics/visits/', views.site_visits_view, name='site_visits'),
    path('analytics/search-queries/', views.search_queries_view, name='search_queries'),
    
    # Approval Queue
    path('approvals/', views.approval_queue, name='approval_queue'),
    
    # Audit Logs
    path('audit-logs/', views.audit_logs, name='audit_logs'),
    
    # Memes Management
    path('memes/', views.memes_management, name='memes'),
    path('memes/<int:meme_id>/', views.meme_detail, name='meme_detail'),
    path('memes/<int:meme_id>/delete/', views.delete_meme, name='delete_meme'),
    path('memes/bulk-action/', views.bulk_action_memes, name='bulk_action_memes'),
    
    # Settings
    path('settings/', views.settings_page, name='settings'),
]
