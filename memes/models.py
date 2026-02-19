from django.db import models
from django.conf import settings


class Meme(models.Model):
    MEME_TYPES = [
        ('text', 'Text'),
        ('image', 'Image'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='memes')
    meme_type = models.CharField(max_length=10, choices=MEME_TYPES, default='text')
    title = models.CharField(max_length=255, blank=True)
    content = models.TextField(blank=True, help_text="Text content for text memes")
    image = models.ImageField(upload_to='memes/', blank=True, null=True)
    likes = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='liked_memes', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Meme #{self.id} by {self.user.email}"
    
    @property
    def like_count(self):
        return self.likes.count()
    
    class Meta:
        ordering = ['-created_at']
