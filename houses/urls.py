from django.urls import path
from . import views

urlpatterns = [
    path('', views.list_houses, name='list-houses'),
    path('<int:pk>/', views.get_house, name='get-house'),
    path('create/', views.create_house, name='create-house'),
    path('<int:pk>/update/', views.update_house, name='update-house'),
    path('my/', views.my_houses, name='my-houses'),
    path('<int:pk>/like/', views.like_house, name='like-house'),
    path('<int:pk>/delete-request/', views.request_delete_house, name='request-delete-house'),
    path('messages/', views.get_messages, name='get-messages'),
    path('messages/send/', views.send_message, name='send-message'),
    path('messages/mark-read/', views.mark_messages_read, name='mark-messages-read'),
    path('messages/unread-count/', views.messages_unread_count, name='messages-unread-count'),
    path('conversations/', views.list_conversations, name='list-conversations'),
]
