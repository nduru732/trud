from django.urls import path
from . import views

urlpatterns = [
    path('', views.get_memes, name='memes'),
    path('create/', views.create_meme, name='create-meme'),
    path('<int:pk>/', views.get_meme, name='meme-detail'),
    path('<int:pk>/like/', views.like_meme, name='like-meme'),
]
