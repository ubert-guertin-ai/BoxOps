from typing import Any
from django.db.models import QuerySet
from rest_framework import mixins, status, viewsets
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Conversation
from .serializers import (
    ConversationDetailSerializer,
    ConversationSerializer,
    MessageSerializer,
    PromptSerializer,
)
from .services import send_prompt, start_conversation


class ChatView(APIView):
    authentication_classes: list[Any] = []

    def post(self, request: Request) -> Response:
        serializer = PromptSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        conversation, messages = send_prompt(**serializer.validated_data)
        return Response(
            {
                "conversation": ConversationSerializer(conversation).data,
                "messages": MessageSerializer(messages, many=True).data,
            }
        )


class ConversationViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    queryset: QuerySet[Conversation] = Conversation.objects.all()
    lookup_field: str = "uuid"
    lookup_value_converter: str = "uuid"
    authentication_classes: list[Any] = []
    http_method_names: list[str] = ["get", "post", "patch", "delete", "head", "options"]

    def create(self, request: Request) -> Response:
        conversation = start_conversation()
        return Response(
            ConversationDetailSerializer(conversation).data, status=status.HTTP_201_CREATED
        )

    def get_serializer_class(self) -> type[ConversationSerializer]:
        if self.action == "retrieve":
            return ConversationDetailSerializer
        return ConversationSerializer
