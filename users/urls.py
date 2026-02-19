from django.urls import path
from . import views

urlpatterns = [
    path('signup/', views.signup, name='signup'),
    path('login/', views.login, name='login'),
    path('logout/', views.logout, name='logout'),
    path('me/', views.get_current_user, name='current-user'),
    path('profile/', views.profile, name='profile'),
    path('profile/picture/', views.profile_picture, name='profile-picture'),
    path('profile/delete/', views.request_delete_account, name='request-delete'),
    path('profile/delete/cancel/', views.cancel_delete_request, name='cancel-delete'),
    path('search-by-phone/', views.search_user_by_phone, name='search-by-phone'),
    path('search/', views.search_users, name='search-users'),
    path('profile/<int:pk>/', views.profile_by_id, name='profile-by-id'),
    path('recent-searches/', views.recent_user_searches_list, name='recent-user-searches'),
    path('recent-searches/save/', views.recent_user_searches_save, name='recent-user-searches-save'),
]
