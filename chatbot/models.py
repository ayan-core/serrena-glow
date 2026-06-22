from django.db import models
from django.utils import timezone


class ChatSession(models.Model):
    """Track chatbot sessions for analytics."""
    session_key = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(default=timezone.now)
    last_active = models.DateTimeField(auto_now=True)
    message_count = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"Session {self.session_key[:8]}… ({self.message_count} msgs)"


class ChatMessage(models.Model):
    """Store chat messages for history & analytics."""
    ROLE_CHOICES = [('user', 'User'), ('bot', 'Bot')]

    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE, related_name='messages')
    role = models.CharField(max_length=4, choices=ROLE_CHOICES)
    content = models.TextField()
    used_ai = models.BooleanField(default=False, help_text="Whether this response used AI API")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"[{self.role}] {self.content[:60]}…"
