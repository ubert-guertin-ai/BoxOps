from typing import Any
from uuid import UUID

from rest_framework import serializers
from .models import Conversation, Message


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ["role", "type", "content", "created_at"]


class ConversationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Conversation
        fields = ["uuid", "title", "is_finished", "created_at", "updated_at"]

    def update(self, instance: Conversation, validated_data: dict[str, Any]) -> Conversation:
        # Only a new message changes updated_at, so renaming keeps the history order
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save(update_fields=list(validated_data))
        return instance


class ConversationDetailSerializer(ConversationSerializer):
    messages = MessageSerializer(many=True, read_only=True)

    class Meta(ConversationSerializer.Meta):
        fields = [*ConversationSerializer.Meta.fields, "messages"]


class PromptSerializer(serializers.Serializer):
    prompt = serializers.CharField(max_length=4000)
    # Leave empty to start a new conversation
    conversation = serializers.UUIDField(required=False, allow_null=True, default=None)

    # Selects the system prompt for this answer
    grumpy = serializers.BooleanField(required=False, default=False)

    def validate_conversation(self, value: UUID | None) -> Conversation | None:
        if value is None:
            return None
        conversation = Conversation.objects.filter(uuid=value).first()
        if conversation is None:
            raise serializers.ValidationError("This conversation does not exist.")
        if conversation.is_finished:
            raise serializers.ValidationError("This conversation is finished.")
        return conversation
