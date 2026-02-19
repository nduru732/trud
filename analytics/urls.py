from django.urls import path
from . import views

urlpatterns = [
    # Admin API endpoints
    path('admin/users/create/', views.create_user_by_admin, name='admin-create-user'),
    path('admin/users/', views.get_all_users, name='admin-users'),
    path('admin/users/<int:pk>/', views.update_user_by_admin, name='admin-update-user'),
    path('admin/houses/', views.get_admin_houses, name='admin-houses'),
    path('admin/houses/create/', views.create_house_by_admin, name='admin-create-house'),
    path('admin/houses/<int:pk>/approve/', views.approve_house, name='admin-approve-house'),
    path('admin/houses/<int:pk>/reject/', views.reject_house, name='admin-reject-house'),
    path('admin/delete-requests/', views.get_delete_requests, name='admin-delete-requests'),
    path('admin/delete-requests/<int:pk>/process/', views.process_delete_request, name='admin-process-delete'),
    
    # Analytics endpoints
    path('analytics/signups-by-time/', views.signups_by_time, name='signups-by-time'),
    path('analytics/visits-by-time/', views.visits_by_time, name='visits-by-time'),
    path('analytics/houses-by-time/', views.houses_by_time, name='houses-by-time'),
    path('analytics/most-liked-houses/', views.most_liked_houses, name='most-liked-houses'),
    path('analytics/house-types/', views.house_types_stats, name='house-types'),
    path('analytics/locations/', views.locations_stats, name='locations'),
    path('analytics/most-searched-prices/', views.most_searched_prices, name='most-searched-prices'),
    path('analytics/available-houses/', views.available_houses_stats, name='available-houses'),
    
    # Legacy analytics endpoints for frontend compatibility
    path('analytics/signups/', views.signups_analytics, name='signups-analytics'),
    path('analytics/visits/', views.visits_analytics, name='visits-analytics'),
    path('analytics/houses/', views.houses_analytics, name='houses-analytics'),
    path('analytics/most-liked/', views.most_liked_analytics, name='most-liked-analytics'),
    path('analytics/prices/', views.prices_analytics, name='prices-analytics'),
    path('analytics/types/', views.types_analytics, name='types-analytics'),
    path('analytics/admin-pro-accounts/', views.admin_pro_accounts, name='admin-pro-accounts'),
    
    # Settings
    path('settings/', views.site_settings, name='site-settings'),
    # Activities & saved searches
    path('activities/', views.activities_list, name='activities-list'),
    path('activities/stats/', views.activities_stats, name='activities-stats'),
    path('activities/recent/', views.recent_views_list, name='activities-recent'),
    path('activities/liked/', views.liked_list, name='activities-liked'),
    path('activities/contact/', views.track_contact, name='activities-contact'),
    path('activities/track/', views.track_activity, name='activities-track'),
    path('saved-searches/', views.saved_searches_list, name='saved-searches-list'),
    path('saved-searches/<int:pk>/', views.saved_search_delete, name='saved-search-delete'),
]
