from django.urls import path
from . import views

app_name = 'messaging'

urlpatterns = [
    path('inbox/', views.inbox, name='inbox'),
    path('sent/', views.sent, name='sent'),
    path('compose/', views.compose, name='compose'),
    path('compose/reply/<int:reply_to_id>/', views.compose, name='reply'),
    path('message/<int:message_id>/', views.message_detail, name='message_detail'),
    path('message/<int:message_id>/delete/', views.message_delete, name='message_delete'),
    path('api/unread-count/', views.unread_count_ajax, name='unread_count_ajax'),
]
