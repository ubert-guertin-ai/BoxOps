import json
from io import StringIO
from unittest.mock import Mock, patch

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from pydantic import ValidationError

from product.models import Product

from .agent import AgentError, REFUSAL, load_history, run_agent
from .models import Conversation, Message
from .tools import Respond, get_product_details, search_product


def call(name, **args):
    return AIMessage("", tool_calls=[{"name": name, "args": args, "id": "call_1"}])


def make_product(sku, **fields):
    defaults = {
        "name": sku, "slug": sku.lower(), "category": "Tables", "sub_category": "Desks",
        "color_family": "Black", "primary_material": "Solid oak", "width_cm": 120, "weight_kg": 30,
        "price": 100, "stock_quantity": 5,
    }  # fmt: skip
    return Product.objects.create(sku=sku, **{**defaults, **fields})


class ToolTests(TestCase):
    def search(self, **filters):
        result = json.loads(search_product.invoke(filters))
        self.assertEqual(result["total"], len(result["products"]))
        return [p["sku"] for p in result["products"]]

    def test_search_filters(self):
        make_product("A", price=300)
        make_product("B", price=200, width_cm=160, color_family="White")
        make_product("C", price=100, weight_kg=70, primary_material="Walnut veneer")
        make_product("SOLD-OUT", stock_quantity=0, price=50)
        make_product("OLD", status=Product.Status.DISCONTINUED)

        self.assertEqual(self.search(), ["C", "B", "A"])
        self.assertEqual(self.search(in_stock=False), ["SOLD-OUT", "C", "B", "A"])
        self.assertEqual(self.search(sub_category="desks", color_family="black"), ["C", "A"])
        self.assertEqual(self.search(material="OAK", max_width_cm=120), ["A"])
        self.assertEqual(self.search(min_weight_kg=60), ["C"])
        self.assertEqual(self.search(min_price=200, max_price=250), ["B"])
        self.assertEqual(self.search(category="Beds"), [])
        with self.assertRaises(ValidationError):
            search_product.invoke({"colour": "Black"})

    def test_details(self):
        make_product("A", care_instructions="Wipe clean.")
        details = json.loads(get_product_details.invoke({"sku": "a"}))
        self.assertEqual(details["care_instructions"], "Wipe clean.")

    def test_respond_rejects_inconsistent_answers(self):
        for args in (
            {"type": "text", "text": ""},
            {"type": "other", "text": "Hi"},
            {"type": "choice_product", "text": "Choose"},
            {"type": "text", "text": "Hi", "product_skus": ["A"]},
            {"type": "form", "text": "Details?"},
            {"type": "text", "text": "Hi", "goodbye": "Bye!"},
            {"type": "form", "text": "?", "fields": [{"name": "a", "label": "A", "type": "select"}]},
            {"type": "form", "text": "?", "fields": [{"name": "a", "label": "A", "type": "text"}] * 2},
        ):
            with self.subTest(args=args), self.assertRaises(ValidationError):
                Respond.model_validate(args)


class AgentTests(TestCase):
    def run_script(self, *answers, conversation=None):
        self.model = Mock()
        self.model.invoke.side_effect = answers
        with patch("chat.agent.get_model", return_value=self.model):
            return run_agent("Hello", conversation)

    def last_input(self):
        return self.model.invoke.call_args.args[0]

    def test_searches_then_shows_products(self):
        make_product("A")
        make_product("B", price=50)
        type_, content = self.run_script(
            call("search_product", sub_category="Desks"),
            call("get_product_details", sku="A"),
            call("respond", type="choice_product", text="Choose", product_skus=["A", "B"]),
        )
        self.assertEqual(type_, Message.Type.CHOICE_CARD)
        self.assertEqual(content["text"], "Choose")
        self.assertEqual([p["sku"] for p in content["products"]], ["A", "B"])
        self.assertIn('"total": 2', self.last_input()[-3].content)
        json.dumps(content)

    def test_other_answer_types(self):
        fields = [{"name": "width", "label": "Width", "type": "number", "unit": "cm"}]
        self.assertEqual(
            self.run_script(call("respond", type="form", text="Details?", fields=fields)),
            ("form", {"text": "Details?", "fields": fields}),
        )
        self.assertEqual(
            self.run_script(call("respond", type="yes_no", text="Happy?")),
            ("yes_no", {"text": "Happy?"}),
        )
        self.assertEqual(
            self.run_script(call("respond", type="yes_no", text="Happy?", goodbye="Bye!")),
            ("yes_no", {"text": "Happy?", "goodbye": "Bye!"}),
        )

    def test_the_model_can_correct_its_mistakes(self):
        answer = self.run_script(
            call("unknown"),
            call("search_product", colour="Black"),
            call("get_product_details", sku="NOPE"),
            call("respond", type="choice_product", text="Choose", product_skus=["NOPE"]),
            call("respond", type="text", text="Sorry!"),
        )
        self.assertEqual(answer, ("text", {"text": "Sorry!"}))
        errors = [m for m in self.last_input() if isinstance(m, ToolMessage)]
        self.assertEqual([m.status for m in errors], ["error"] * 4)
        self.assertIn("NOPE", errors[-1].content)

    def test_refusal_and_unexpected_stop(self):
        refused = AIMessage("", response_metadata={"stop_reason": "refusal"})
        self.assertEqual(self.run_script(refused), ("text", {"text": REFUSAL}))
        with self.assertRaises(AgentError):
            self.run_script(AIMessage("", response_metadata={"stop_reason": "max_tokens"}))

    def test_history_comes_from_the_database(self):
        call_command("seed_products", count=20, stdout=StringIO())
        call_command("seed_conversations", stdout=StringIO())
        conversation = Conversation.objects.get()

        history = load_history(conversation)
        self.assertIsInstance(history[0], HumanMessage)  # the greeting is skipped
        calls = [m.tool_calls[0] for m in history if isinstance(m, AIMessage)]
        self.assertEqual(
            {c["args"]["type"] for c in calls}, {"text", "yes_no", "choice_product", "form"}
        )
        for c in calls:
            Respond.model_validate(c["args"])

        self.run_script(call("respond", type="text", text="Hi"), conversation=conversation)
        self.assertEqual(self.last_input()[-1].content, "Hello")
        self.assertEqual(len(self.last_input()), len(history) + 2)

    def test_failure_returns_503_and_saves_nothing(self):
        with (
            patch("chat.services.run_agent", side_effect=RuntimeError),
            self.assertLogs("chat.services", "ERROR"),
        ):
            res = self.client.post(reverse("chat"), {"prompt": "hi"}, content_type="application/json")
        self.assertEqual(res.status_code, 503)
        self.assertFalse(Message.objects.exists())
