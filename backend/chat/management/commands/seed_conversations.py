import math
from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from chat.models import Conversation, Message
from chat.services import GREETING
from product.models import Product
from product.serializers import ProductSerializer

USER, BOT = Message.Role.USER, Message.Role.BOT
TEXT, CHOICE_CARD = Message.Type.TEXT, Message.Type.CHOICE_CARD
FORM, YES_NO = Message.Type.FORM, Message.Type.YES_NO


class Command(BaseCommand):
    help = "Add a demo conversation (choosing a desk) that uses every type of message."

    @transaction.atomic
    def handle(self, *args: Any, **options: Any) -> None:
        desks = list(
            Product.objects.filter(
                sub_category="Desks", status=Product.Status.ACTIVE, stock_quantity__gt=0
            ).order_by("price")[:4]
        )
        if not desks:
            raise CommandError("No desk in stock. Run `python manage.py seed_products` first.")

        conversation = Conversation.objects.create(title="A desk for my home office")
        for role, type_, content in build_messages(desks):
            conversation.messages.create(role=role, type=type_, content=content)
        self.stdout.write(self.style.SUCCESS(f'Created the conversation "{conversation}".'))


def build_messages(desks: list[Product]) -> list[tuple[str, str, dict[str, Any]]]:
    """Everything the bot says about the desks comes from the catalog."""
    desk = desks[0]
    # Limits that all the suggested desks respect
    max_width = math.ceil(max(d.width_cm for d in desks) / 10) * 10
    max_price = math.ceil(max(d.price for d in desks) / 50) * 50
    found = "I found a desk that fits" if len(desks) == 1 else f"I found {len(desks)} desks that fit"
    assembly = (
        f"You will need to assemble it, which takes about {desk.estimated_assembly_minutes} minutes."
        if desk.assembly_required
        else "It is delivered fully assembled."
    )

    return [
        (BOT, TEXT, {"text": GREETING}),
        (USER, TEXT, {"text": "Hi! I'm setting up a home office in my bedroom and I need a desk."}),
        (
            BOT,
            FORM,
            {
                "text": "Nice project! Tell me a bit more, so I only show you desks that fit.",
                "fields": [
                    {
                        "name": "use",
                        "label": "Main use",
                        "type": "select",
                        "options": ["Computer work", "Studying", "Drawing and crafts"],
                        "required": True,
                    },
                    {
                        "name": "width",
                        "label": "Maximum width",
                        "type": "number",
                        "unit": "cm",
                        "required": True,
                    },
                    {"name": "budget", "label": "Maximum budget", "type": "number", "unit": "USD"},
                    {"name": "details", "label": "Other details", "type": "text"},
                ],
            },
        ),
        (
            USER,
            TEXT,
            {
                "text": (
                    "Main use: Computer work\n"
                    f"Maximum width: {max_width} cm\n"
                    f"Maximum budget: {max_price} USD\n"
                    "Other details: I have two screens"
                )
            },
        ),
        (
            BOT,
            CHOICE_CARD,
            {
                "text": f"{found} your space and your budget. Which one do you prefer?",
                "products": [dict(p) for p in ProductSerializer(desks, many=True).data],
            },
        ),
        (USER, TEXT, {"text": f"I choose: {desk.name} ({desk.sku})"}),
        (
            BOT,
            TEXT,
            {
                "text": (
                    f"Good choice! The {desk.name} is {desk.width_cm:.0f} cm wide and "
                    f"{desk.depth_cm:.0f} cm deep, and it holds up to {desk.max_load_kg:.0f} kg, "
                    f"so your two screens are no problem.\n\n{assembly} It is in stock, with a "
                    f"delivery time of {desk.lead_time_days} day(s)."
                )
            },
        ),
        (USER, TEXT, {"text": "Great! Is there a warranty?"}),
        (
            BOT,
            YES_NO,
            {
                "text": (
                    f"Yes, it has a {desk.warranty_months}-month warranty. "
                    "Would you like to know how to take care of it?"
                )
            },
        ),
        (USER, TEXT, {"text": "Yes"}),
        (BOT, TEXT, {"text": desk.care_instructions}),
        # Left unanswered, so the buttons can be tried on the page
        (
            BOT,
            YES_NO,
            {
                "text": f"Are you happy with the {desk.name}?",
                "goodbye": f"Great, enjoy your {desk.name}! See you soon.",
            },
        ),
    ]
