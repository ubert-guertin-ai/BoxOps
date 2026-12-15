import logging
from typing import Any

from django.db import transaction
from django.utils.text import Truncator
from rest_framework import status
from rest_framework.exceptions import APIException

from .agent import run_agent
from .models import Conversation, Message

logger = logging.getLogger(__name__)

DEFAULT_TITLE = "New conversation"
GREETING = "Hi! How can I help you?"


class BotUnavailable(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "The assistant is not available right now."


def generate_reply(
    prompt: str, conversation: Conversation | None, grumpy: bool
) -> tuple[str, dict[str, Any]]:
    """Return the type and content of the bot's message (see Message for the formats)."""
    try:
        return run_agent(prompt, conversation, grumpy)
    except Exception as error:  # API error, missing key, too many steps...
        logger.exception("The agent failed")
        raise BotUnavailable from error


@transaction.atomic
def start_conversation() -> Conversation:
    """Return a conversation that only contains the bot's greeting."""
    # Reuse the one the user has not answered yet, to keep the history clean
    unused = (
        Conversation.objects.filter(is_finished=False)
        .exclude(messages__role=Message.Role.USER)
        .first()
    )
    if unused is not None:
        return unused

    # The first prompt replaces this title
    conversation = Conversation.objects.create(title=DEFAULT_TITLE)
    conversation.messages.create(role=Message.Role.BOT, content={"text": GREETING})
    return conversation


def get_goodbye(conversation: Conversation | None) -> str | None:
    """Return the goodbye message if the bot has just asked the user to confirm their choice."""
    last = conversation.messages.last() if conversation else None
    return last.content.get("goodbye") if last and last.role == Message.Role.BOT else None


def send_prompt(
    prompt: str, conversation: Conversation | None, grumpy: bool = False
) -> tuple[Conversation, list[Message]]:
    """
    Answer the prompt, then save and return the new messages. Nothing is saved if the bot fails.
    Without a conversation, a new one is started and its greeting is returned too.
    The conversation is closed when the user is happy with their choice.
    """
    goodbye = get_goodbye(conversation)
    if goodbye and prompt.strip().lower() in {"oui", "yes"}:  # the button, no need for the model
        finished = True
        reply_type, reply_content = Message.Type.TEXT, {"text": goodbye}
    else:
        # The model understands the other ways to say yes ("ok je le prends"), but it can only
        # close the conversation right after the confirmation question
        reply_type, reply_content = generate_reply(prompt, conversation, grumpy)
        finished = bool(reply_content.pop("finished", False) and goodbye)

    with transaction.atomic():
        new_messages: list[Message] = []
        if conversation is None:
            conversation = start_conversation()
            new_messages = list(conversation.messages.all())

        if conversation.title == DEFAULT_TITLE:
            conversation.title = Truncator(" ".join(prompt.split())).chars(80)
        conversation.is_finished = finished
        conversation.save(update_fields=["title", "is_finished", "updated_at"])

        question = conversation.messages.create(role=Message.Role.USER, content={"text": prompt})
        reply = conversation.messages.create(
            role=Message.Role.BOT, type=reply_type, content=reply_content
        )

    return conversation, [*new_messages, question, reply]
