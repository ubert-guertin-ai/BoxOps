import uuid
from django.db import models


class Conversation(models.Model):
    id = models.BigAutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)

    title = models.CharField(max_length=255)
    is_finished = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "conversations"
        ordering = ["-updated_at", "-id"]

    def __str__(self) -> str:
        return self.title


class Message(models.Model):
    """
    The shape of `content` depends on `type`:
    - text:        {"text": "..."}
    - choice_card: {"text": "...", "products": [<product as returned by /api/products/>]}
    - form:        {"text": "...", "fields": [{"name", "label", "type", ...}]}
    - yes_no:      {"text": "..."}, with "goodbye": "..." when answering Yes ends the conversation
    """

    class Role(models.TextChoices):
        USER = "user", "User"
        BOT = "bot", "Bot"

    class Type(models.TextChoices):
        TEXT = "text", "Text"
        CHOICE_CARD = "choice_card", "Choice card"
        FORM = "form", "Form"
        YES_NO = "yes_no", "Yes/No"

    id = models.BigAutoField(primary_key=True)
    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name="messages"
    )
    role = models.CharField(max_length=10, choices=Role)
    type = models.CharField(max_length=20, choices=Type, default=Type.TEXT)
    content = models.JSONField()

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "message"
        ordering = ["id"]

    def __str__(self) -> str:
        return f"{self.role} ({self.type})"
