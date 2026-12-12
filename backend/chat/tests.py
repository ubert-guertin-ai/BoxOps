from io import StringIO
from unittest.mock import patch
from uuid import uuid4

from django.core.management import CommandError, call_command
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Conversation, Message
from .services import GREETING


class EchoBotMixin:
    """Replace the agent, so these tests never call the Claude API."""

    def setUp(self):
        super().setUp()
        bot = patch(
            "chat.services.generate_reply",
            side_effect=lambda prompt, conversation: ("text", {"text": f"You said: {prompt}"}),
        )
        bot.start()
        self.addCleanup(bot.stop)


class ChatViewTests(EchoBotMixin, APITestCase):
    def send(self, **body):
        return self.client.post(reverse("chat"), body, format="json")

    def test_first_prompt_creates_a_conversation(self):
        res = self.send(prompt="I need\na sofa")

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        conversation = Conversation.objects.get()
        self.assertEqual(conversation.title, "I need a sofa")
        self.assertFalse(conversation.is_finished)
        self.assertEqual(res.json()["conversation"]["uuid"], str(conversation.uuid))
        self.assertEqual([m["role"] for m in res.json()["messages"]], ["bot", "user", "bot"])
        self.assertEqual(
            list(conversation.messages.values_list("role", "type", "content")),
            [
                ("bot", "text", {"text": GREETING}),
                ("user", "text", {"text": "I need\na sofa"}),
                ("bot", "text", {"text": "You said: I need\na sofa"}),
            ],
        )

    def test_next_prompt_continues_the_conversation(self):
        uuid = self.send(prompt="one").json()["conversation"]["uuid"]
        self.send(prompt="two", conversation=uuid)

        self.assertEqual(Conversation.objects.get().title, "one")
        self.assertEqual(Message.objects.count(), 5)

    def test_saves_special_messages(self):
        for reply in (
            (Message.Type.CHOICE_CARD, {"text": "Choose", "products": [{"name": "Sofa"}]}),
            (Message.Type.FORM, {"text": "Details?", "fields": [{"name": "room"}]}),
            (Message.Type.YES_NO, {"text": "Do you like it?"}),
        ):
            with self.subTest(type=reply[0]), patch(
                "chat.services.generate_reply", return_value=reply
            ):
                message = self.send(prompt="hello").json()["messages"][-1]
                self.assertEqual((message["type"], message["content"]), reply)

    def test_yes_closes_the_conversation_only_for_the_final_question(self):
        for content, prompt, finished in (
            ({"text": "Happy?", "goodbye": "Bye!"}, "Yes", True),
            ({"text": "Happy?", "goodbye": "Bye!"}, "No", False),
            ({"text": "Do you have pets?"}, "Yes", False),
        ):
            with self.subTest(content=content, prompt=prompt):
                conversation = Conversation.objects.create(title="Sofa")
                conversation.messages.create(role="bot", type="yes_no", content=content)
                res = self.send(prompt=prompt, conversation=str(conversation.uuid)).json()

                self.assertEqual(res["conversation"]["is_finished"], finished)
                conversation.refresh_from_db()
                self.assertEqual(conversation.is_finished, finished)
                expected = "Bye!" if finished else f"You said: {prompt}"
                self.assertEqual(res["messages"][-1]["content"], {"text": expected})

    def test_saves_nothing_when_the_bot_fails(self):
        self.client.raise_request_exception = False
        with patch("chat.services.generate_reply", side_effect=RuntimeError):
            self.assertEqual(self.send(prompt="hello").status_code, 500)
        self.assertFalse(Conversation.objects.exists())

    def test_rejects_missing_or_blank_prompt(self):
        for body in ({}, {"prompt": "   "}):
            with self.subTest(body=body):
                res = self.send(**body)
                self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("prompt", res.json())

    def test_rejects_finished_unknown_or_invalid_conversation(self):
        finished = Conversation.objects.create(title="Done", is_finished=True)
        for uuid in (str(finished.uuid), str(uuid4()), "nope"):
            with self.subTest(uuid=uuid):
                res = self.send(prompt="hello", conversation=uuid)
                self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("conversation", res.json())
        self.assertFalse(Message.objects.exists())


class ConversationApiTests(EchoBotMixin, APITestCase):
    def test_new_conversation_starts_with_the_greeting(self):
        res = self.client.post(reverse("conversation-list"))

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            [(m["role"], m["content"]) for m in res.json()["messages"]],
            [("bot", {"text": GREETING})],
        )

        sent = self.client.post(
            reverse("chat"), {"prompt": "a sofa", "conversation": res.json()["uuid"]}, format="json"
        ).json()
        self.assertEqual(sent["conversation"]["uuid"], res.json()["uuid"])
        self.assertEqual(sent["conversation"]["title"], "a sofa")
        self.assertEqual([m["role"] for m in sent["messages"]], ["user", "bot"])

    def test_reuses_a_conversation_only_until_it_is_answered_or_finished(self):
        def start():
            return self.client.post(reverse("conversation-list")).json()["uuid"]

        first = start()
        self.assertEqual(start(), first)

        self.client.post(reverse("chat"), {"prompt": "hi", "conversation": first}, format="json")
        second = start()
        self.assertNotEqual(second, first)

        Conversation.objects.filter(uuid=second).update(is_finished=True)
        self.assertNotIn(start(), [first, second])

    def test_lists_latest_activity_first_without_messages(self):
        first = self.client.post(reverse("chat"), {"prompt": "first"}, format="json").json()
        self.client.post(reverse("chat"), {"prompt": "second"}, format="json")
        self.client.post(
            reverse("chat"),
            {"prompt": "again", "conversation": first["conversation"]["uuid"]},
            format="json",
        )

        res = self.client.get(reverse("conversation-list")).json()
        self.assertEqual([c["title"] for c in res], ["first", "second"])
        self.assertNotIn("messages", res[0])

    def test_returns_messages_in_order_and_can_be_finished(self):
        self.client.post(reverse("chat"), {"prompt": "hello"}, format="json")
        url = reverse("conversation-detail", args=[Conversation.objects.get().uuid])

        self.assertEqual([m["role"] for m in self.client.get(url).json()["messages"]], ["bot", "user", "bot"])
        self.assertEqual(self.client.patch(url, {"is_finished": True}, format="json").status_code, 200)
        self.assertTrue(Conversation.objects.get().is_finished)

    def test_rename_keeps_the_order_and_the_first_prompt_keeps_the_new_name(self):
        empty = self.client.post(reverse("conversation-list")).json()["uuid"]
        Conversation.objects.create(title="Latest")
        url = reverse("conversation-detail", args=[empty])

        res = self.client.patch(url, {"title": "My sofa"}, format="json")
        self.assertEqual(res.json()["title"], "My sofa")
        self.assertEqual(self.client.patch(url, {"title": " "}, format="json").status_code, 400)
        listed = self.client.get(reverse("conversation-list")).json()
        self.assertEqual([c["title"] for c in listed], ["Latest", "My sofa"])

        self.client.post(reverse("chat"), {"prompt": "hi", "conversation": empty}, format="json")
        self.assertEqual(Conversation.objects.get(uuid=empty).title, "My sofa")

    def test_delete_removes_the_conversation_and_its_messages(self):
        kept = Conversation.objects.create(title="Kept", is_finished=True)
        deleted = self.client.post(reverse("conversation-list")).json()["uuid"]
        Conversation.objects.filter(uuid=deleted).update(title="Deleted")

        url = reverse("conversation-detail", args=[deleted])
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Conversation.objects.get(), kept)
        self.assertFalse(Message.objects.exists())


class SeedConversationsTests(APITestCase):
    def test_creates_a_conversation_with_every_message_type(self):
        call_command("seed_products", count=20, stdout=StringIO())
        call_command("seed_conversations", stdout=StringIO())

        conversation = Conversation.objects.get()
        res = self.client.get(reverse("conversation-detail", args=[conversation.uuid]))
        self.assertEqual({m["type"] for m in res.json()["messages"]}, set(Message.Type.values))
        for message in conversation.messages.all():
            message.full_clean()

    def test_needs_products(self):
        with self.assertRaises(CommandError):
            call_command("seed_conversations", stdout=StringIO())
