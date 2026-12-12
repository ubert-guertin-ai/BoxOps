from decimal import Decimal
from typing import Any

from django.core.management.base import BaseCommand, CommandParser
from django.db import transaction
from django.utils.text import slugify
from faker import Faker

from product.models import Product

# Ranges are (min, max): width, depth and height in cm, weight in kg, price in USD.
# "seat" is the seat height range in cm and "seats" the possible seating capacities.
FURNITURE: list[dict[str, Any]] = [
    {"type": "Dining Table", "category": "Tables", "rooms": ["Dining room", "Kitchen"],
     "width": (120, 220), "depth": (75, 100), "height": (73, 76), "weight": (25, 60),
     "load": (50, 100), "price": (149, 899), "seats": [4, 6, 8]},
    {"type": "Coffee Table", "category": "Tables", "rooms": ["Living room"],
     "width": (80, 120), "depth": (50, 70), "height": (38, 48), "weight": (10, 28),
     "load": (20, 40), "price": (49, 299)},
    {"type": "Desk", "category": "Tables", "rooms": ["Office", "Bedroom"],
     "width": (100, 160), "depth": (55, 80), "height": (72, 76), "weight": (18, 40),
     "load": (40, 80), "price": (89, 499)},
    {"type": "Dining Chair", "category": "Chairs", "rooms": ["Dining room", "Kitchen"],
     "width": (42, 52), "depth": (45, 56), "height": (78, 98), "weight": (4, 9),
     "load": (110, 130), "price": (29, 179), "seat": (44, 48), "seats": [1]},
    {"type": "Armchair", "category": "Chairs", "rooms": ["Living room", "Bedroom"],
     "width": (68, 90), "depth": (72, 92), "height": (78, 105), "weight": (14, 30),
     "load": (110, 150), "price": (129, 699), "seat": (40, 46), "seats": [1],
     "upholstered": True},
    {"type": "Sofa", "category": "Sofas", "rooms": ["Living room"],
     "width": (150, 260), "depth": (85, 105), "height": (75, 95), "weight": (45, 95),
     "load": (220, 400), "price": (399, 1899), "seat": (41, 47), "seats": [2, 3, 4],
     "upholstered": True},
    {"type": "Bed Frame", "category": "Beds", "rooms": ["Bedroom"],
     "width": (97, 190), "depth": (206, 216), "height": (85, 120), "weight": (30, 75),
     "load": (200, 350), "price": (149, 999)},
    {"type": "Bookcase", "category": "Storage", "rooms": ["Living room", "Office"],
     "width": (60, 120), "depth": (28, 40), "height": (106, 210), "weight": (20, 50),
     "load": (60, 150), "price": (59, 399)},
    {"type": "Wardrobe", "category": "Storage", "rooms": ["Bedroom"],
     "width": (80, 200), "depth": (55, 65), "height": (180, 236), "weight": (50, 120),
     "load": (80, 200), "price": (179, 1299)},
    {"type": "Garden Bench", "category": "Outdoor", "rooms": ["Garden", "Balcony"],
     "width": (110, 160), "depth": (55, 70), "height": (80, 92), "weight": (12, 28),
     "load": (200, 300), "price": (79, 399), "seat": (42, 46), "seats": [2, 3],
     "outdoor": True},
]

INDOOR_MATERIALS = ["Solid oak", "Solid pine", "Birch plywood", "Walnut veneer", "Particleboard"]
OUTDOOR_MATERIALS = ["Solid acacia", "Solid teak", "Powder-coated aluminium"]
SECONDARY_MATERIALS = ["Steel", "Aluminium", "Bamboo", "Tempered glass"]
UPHOLSTERY = ["Linen blend", "Polyester", "Velvet", "Wool blend", "Leather"]
FINISHES = ["Matte lacquer", "Oiled", "Waxed", "Stained"]
STYLES = ["Scandinavian", "Modern", "Industrial", "Rustic", "Minimalist"]
COLORS = [("Snow white", "White"), ("Charcoal", "Grey"), ("Natural oak", "Brown"),
          ("Forest green", "Green"), ("Midnight blue", "Blue"), ("Jet black", "Black")]


class Command(BaseCommand):
    help = "Add fake furniture to the catalog. Each run adds new products."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--count", type=int, default=20, help="products to create (default: 20)")

    @transaction.atomic
    def handle(self, *args: Any, **options: Any) -> None:
        fake = Faker("sv_SE")  # Swedish names, for the IKEA feel
        count = options["count"]
        for i in range(count):
            Product.objects.create(**build_product(fake, FURNITURE[i % len(FURNITURE)]))
        self.stdout.write(self.style.SUCCESS(f"Created {count} products."))


def build_product(fake: Faker, item: dict[str, Any]) -> dict[str, Any]:
    def between(key: str) -> Decimal:
        return Decimal(fake.random_int(*item[key]))

    outdoor = item.get("outdoor", False)
    upholstery = fake.random_element(UPHOLSTERY) if item.get("upholstered") else ""
    material = fake.random_element(OUTDOOR_MATERIALS if outdoor else INDOOR_MATERIALS)
    style = fake.random_element(STYLES)
    room = fake.random_element(item["rooms"])
    color_name, color_family = fake.random_element(COLORS)
    assembly = fake.boolean(chance_of_getting_true=80)
    kind = item["type"].lower()
    article = "an" if style[0] in "AEIOU" else "a"

    name = f"{fake.last_name()} {item['type']}"
    sku = fake.unique.bothify("???-######", letters="ABCDEFGHJKLMNPQRSTUVWXYZ")
    slug = slugify(f"{name}-{sku}")
    width, depth, height = between("width"), between("depth"), between("height")

    cover = f" It is upholstered in {upholstery.lower()}." if upholstery else ""
    build = "Assembly is required." if assembly else "It is delivered fully assembled."

    return {
        "sku": sku,
        "name": name,
        "slug": slug,
        "category": item["category"],
        "sub_category": f"{item['type']}s" if not item["type"].endswith("ch") else f"{item['type']}es",
        "style": style,
        "brand": "BoxOps",
        "room_type": room,
        "short_description": f"{style} {kind} in {material.lower()}, {color_name.lower()}.",
        "long_description": (
            f"The {name} is {article} {style.lower()} {kind} for the {room.lower()}, made of "
            f"{material.lower()} in {color_name.lower()}.{cover} It measures {width} cm wide, "
            f"{depth} cm deep and {height} cm high. {build}"
        ),
        "width_cm": width,
        "depth_cm": depth,
        "height_cm": height,
        "seat_height_cm": between("seat") if "seat" in item else None,
        "weight_kg": between("weight"),
        "max_load_kg": between("load"),
        "primary_material": material,
        "secondary_material": fake.random_element(SECONDARY_MATERIALS),
        "finish": fake.random_element(FINISHES) if "aluminium" not in material else "Powder-coated",
        "color_name": color_name,
        "color_family": color_family,
        "upholstery_material": upholstery,
        "assembly_required": assembly,
        "estimated_assembly_minutes": fake.random_int(15, 120, step=5) if assembly else None,
        # example.com is a placeholder: these PDFs do not exist.
        "instructions_url": f"https://example.com/instructions/{slug}.pdf" if assembly else "",
        "seating_capacity": fake.random_element(item["seats"]) if "seats" in item else None,
        "indoor_outdoor": Product.Usage.OUTDOOR if outdoor else Product.Usage.INDOOR,
        "care_instructions": "Wipe clean with a damp cloth, then dry with a clean cloth.",
        "warranty_months": fake.random_element([12, 24, 60, 120]),
        "price": between("price") + Decimal("0.99"),
        "stock_quantity": fake.random_int(0, 150),
        "lead_time_days": fake.random_int(1, 21),
    }
