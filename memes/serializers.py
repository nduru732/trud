from rest_framework import serializers
from .models import Meme
from users.serializers import UserSerializer


class MemeSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    user_email = serializers.ReadOnlyField(source='user.email')
    like_count = serializers.ReadOnlyField()
    is_liked = serializers.SerializerMethodField()

    class Meta:
        model = Meme
        fields = ['id', 'user', 'user_email', 'meme_type', 'title', 'content', 
                  'image', 'like_count', 'is_liked', 'created_at']
        read_only_fields = ['id', 'user', 'like_count', 'created_at']

    def get_is_liked(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.likes.filter(id=request.user.id).exists()
        return False


class MemeCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Meme
        fields = ['meme_type', 'title', 'content', 'image']
