from decimal import Decimal
from typing import Any

from django.core.management.base import BaseCommand, CommandParser
from django.db import transaction
from django.utils.text import slugify
from faker import Faker

from product.models import Product

# Ranges are (min, max): width, depth and height in cm, weight in kg, price in USD.
# "seat" is the seat height range in cm and "seats" the possible seating capacities.
# "usage" is indoor (default), outdoor or both. "plural" overrides the sub-category name.
FURNITURE: list[dict[str, Any]] = [
    # Tables
    {"type": "Dining Table", "category": "Tables", "rooms": ["Dining room", "Kitchen"],
     "width": (120, 220), "depth": (75, 100), "height": (73, 76), "weight": (25, 60),
     "load": (50, 100), "price": (149, 899), "seats": [4, 6, 8]},
    {"type": "Coffee Table", "category": "Tables", "rooms": ["Living room"],
     "width": (80, 120), "depth": (50, 70), "height": (38, 48), "weight": (10, 28),
     "load": (20, 40), "price": (49, 299)},
    {"type": "Side Table", "category": "Tables", "rooms": ["Living room", "Bedroom"],
     "width": (35, 55), "depth": (35, 55), "height": (45, 60), "weight": (3, 10),
     "load": (10, 25), "price": (25, 149)},
    {"type": "Console Table", "category": "Tables", "rooms": ["Hallway", "Living room"],
     "width": (90, 140), "depth": (30, 40), "height": (75, 85), "weight": (10, 25),
     "load": (20, 40), "price": (79, 449)},
    {"type": "Desk", "category": "Tables", "rooms": ["Office", "Bedroom", "Kids room"],
     "width": (100, 160), "depth": (55, 80), "height": (72, 76), "weight": (18, 40),
     "load": (40, 80), "price": (89, 499)},
    {"type": "Standing Desk", "category": "Tables", "rooms": ["Office"],
     "width": (120, 180), "depth": (70, 80), "height": (65, 125), "weight": (30, 55),
     "load": (70, 120), "price": (299, 999)},
    {"type": "Patio Table", "category": "Outdoor", "rooms": ["Garden", "Balcony", "Terrace"],
     "width": (70, 200), "depth": (70, 100), "height": (72, 75), "weight": (8, 35),
     "load": (40, 80), "price": (69, 599), "seats": [2, 4, 6], "usage": "outdoor"},
    # Chairs and seating
    {"type": "Dining Chair", "category": "Chairs", "rooms": ["Dining room", "Kitchen"],
     "width": (42, 52), "depth": (45, 56), "height": (78, 98), "weight": (4, 9),
     "load": (110, 130), "price": (29, 179), "seat": (44, 48), "seats": [1]},
    {"type": "Office Chair", "category": "Chairs", "rooms": ["Office"],
     "width": (58, 70), "depth": (58, 70), "height": (95, 125), "weight": (12, 22),
     "load": (110, 150), "price": (99, 799), "seat": (42, 54), "seats": [1],
     "upholstered": True},
    {"type": "Bar Stool", "category": "Chairs", "rooms": ["Kitchen", "Dining room"],
     "width": (38, 48), "depth": (38, 50), "height": (75, 105), "weight": (4, 10),
     "load": (100, 130), "price": (39, 249), "seat": (63, 78), "seats": [1]},
    {"type": "Armchair", "category": "Chairs", "rooms": ["Living room", "Bedroom"],
     "width": (68, 90), "depth": (72, 92), "height": (78, 105), "weight": (14, 30),
     "load": (110, 150), "price": (129, 699), "seat": (40, 46), "seats": [1],
     "upholstered": True},
    {"type": "Rocking Chair", "category": "Chairs", "rooms": ["Living room", "Kids room", "Terrace"],
     "width": (60, 75), "depth": (80, 100), "height": (90, 110), "weight": (8, 18),
     "load": (100, 130), "price": (119, 549), "seat": (38, 44), "seats": [1], "usage": "both"},
    {"type": "Lounge Chair", "category": "Outdoor", "rooms": ["Garden", "Terrace", "Balcony"],
     "width": (60, 80), "depth": (75, 190), "height": (30, 95), "weight": (7, 25),
     "load": (110, 150), "price": (59, 449), "seat": (25, 42), "seats": [1], "usage": "outdoor"},
    {"type": "Ottoman", "category": "Chairs", "rooms": ["Living room", "Bedroom"],
     "width": (45, 90), "depth": (45, 60), "height": (38, 46), "weight": (4, 12),
     "load": (90, 120), "price": (49, 299), "seats": [1], "upholstered": True},
    # Sofas
    {"type": "Sofa", "category": "Sofas", "rooms": ["Living room"],
     "width": (150, 260), "depth": (85, 105), "height": (75, 95), "weight": (45, 95),
     "load": (220, 400), "price": (399, 1899), "seat": (41, 47), "seats": [2, 3, 4],
     "upholstered": True},
    {"type": "Corner Sofa", "category": "Sofas", "rooms": ["Living room"],
     "width": (220, 320), "depth": (150, 220), "height": (75, 95), "weight": (80, 150),
     "load": (350, 550), "price": (899, 2999), "seat": (41, 46), "seats": [4, 5, 6],
     "upholstered": True},
    {"type": "Sofa Bed", "category": "Sofas", "rooms": ["Living room", "Office"],
     "width": (180, 240), "depth": (90, 105), "height": (80, 95), "weight": (55, 110),
     "load": (220, 350), "price": (449, 1499), "seat": (42, 47), "seats": [2, 3],
     "upholstered": True},
    {"type": "Loveseat", "category": "Sofas", "rooms": ["Living room", "Bedroom"],
     "width": (130, 160), "depth": (80, 95), "height": (75, 90), "weight": (30, 55),
     "load": (180, 250), "price": (299, 999), "seat": (41, 46), "seats": [2],
     "upholstered": True},
    # Beds
    {"type": "Bed Frame", "category": "Beds", "rooms": ["Bedroom"],
     "width": (97, 190), "depth": (206, 216), "height": (85, 120), "weight": (30, 75),
     "load": (200, 350), "price": (149, 999)},
    {"type": "Bunk Bed", "category": "Beds", "rooms": ["Kids room"],
     "width": (97, 140), "depth": (200, 210), "height": (150, 175), "weight": (40, 80),
     "load": (100, 150), "price": (199, 799)},
    {"type": "Daybed", "category": "Beds", "rooms": ["Living room", "Office", "Kids room"],
     "width": (88, 100), "depth": (200, 210), "height": (60, 95), "weight": (25, 50),
     "load": (150, 250), "price": (179, 699), "seats": [2, 3]},
    {"type": "Crib", "category": "Beds", "rooms": ["Kids room"],
     "width": (66, 76), "depth": (126, 146), "height": (85, 100), "weight": (14, 28),
     "load": (20, 40), "price": (99, 499)},
    # Storage
    {"type": "Bookcase", "category": "Storage", "rooms": ["Living room", "Office"],
     "width": (60, 120), "depth": (28, 40), "height": (106, 210), "weight": (20, 50),
     "load": (60, 150), "price": (59, 399)},
    {"type": "Wardrobe", "category": "Storage", "rooms": ["Bedroom"],
     "width": (80, 200), "depth": (55, 65), "height": (180, 236), "weight": (50, 120),
     "load": (80, 200), "price": (179, 1299)},
    {"type": "Chest of Drawers", "category": "Storage", "rooms": ["Bedroom", "Hallway"],
     "width": (40, 160), "depth": (40, 50), "height": (70, 130), "weight": (20, 60),
     "load": (30, 80), "price": (79, 599), "plural": "Chests of Drawers"},
    {"type": "Nightstand", "category": "Storage", "rooms": ["Bedroom"],
     "width": (35, 55), "depth": (30, 45), "height": (45, 65), "weight": (5, 15),
     "load": (10, 25), "price": (29, 249)},
    {"type": "TV Bench", "category": "Storage", "rooms": ["Living room"],
     "width": (120, 240), "depth": (35, 50), "height": (40, 60), "weight": (20, 55),
     "load": (40, 80), "price": (69, 599), "plural": "TV Benches"},
    {"type": "Sideboard", "category": "Storage", "rooms": ["Dining room", "Living room"],
     "width": (120, 200), "depth": (40, 50), "height": (75, 90), "weight": (35, 80),
     "load": (40, 80), "price": (199, 1199)},
    {"type": "Shoe Cabinet", "category": "Storage", "rooms": ["Hallway"],
     "width": (50, 120), "depth": (17, 35), "height": (80, 150), "weight": (10, 30),
     "load": (15, 40), "price": (49, 299)},
    {"type": "Wall Shelf", "category": "Storage", "rooms": ["Living room", "Kitchen", "Bathroom", "Office"],
     "width": (40, 120), "depth": (15, 30), "height": (3, 30), "weight": (1, 8),
     "load": (5, 30), "price": (12, 129), "plural": "Wall Shelves"},
    {"type": "Bathroom Cabinet", "category": "Storage", "rooms": ["Bathroom"],
     "width": (40, 120), "depth": (15, 50), "height": (50, 180), "weight": (8, 40),
     "load": (10, 40), "price": (49, 499)},
    {"type": "Storage Bench", "category": "Storage", "rooms": ["Hallway", "Bedroom", "Terrace"],
     "width": (80, 140), "depth": (35, 50), "height": (42, 50), "weight": (10, 30),
     "load": (150, 250), "price": (69, 349), "seat": (42, 48), "seats": [2, 3],
     "usage": "both", "plural": "Storage Benches"},
    # Outdoor
    {"type": "Garden Bench", "category": "Outdoor", "rooms": ["Garden", "Balcony"],
     "width": (110, 160), "depth": (55, 70), "height": (80, 92), "weight": (12, 28),
     "load": (200, 300), "price": (79, 399), "seat": (42, 46), "seats": [2, 3],
     "usage": "outdoor", "plural": "Garden Benches"},
    {"type": "Hammock Chair", "category": "Outdoor", "rooms": ["Garden", "Terrace", "Kids room"],
     "width": (80, 120), "depth": (70, 100), "height": (120, 200), "weight": (3, 15),
     "load": (100, 150), "price": (49, 299), "seats": [1, 2], "usage": "both"},
    {"type": "Outdoor Sofa", "category": "Outdoor", "rooms": ["Garden", "Terrace"],
     "width": (140, 240), "depth": (70, 90), "height": (65, 85), "weight": (25, 70),
     "load": (220, 350), "price": (299, 1599), "seat": (38, 44), "seats": [2, 3, 4],
     "upholstered": True, "usage": "outdoor"},
]

INDOOR_MATERIALS = [
    "Solid oak", "Solid pine", "Solid beech", "Solid ash", "Solid walnut", "Solid birch",
    "Birch plywood", "Walnut veneer", "Oak veneer", "Particleboard", "MDF", "Rattan",
    "Bamboo", "Mango wood", "Reclaimed wood", "Steel", "Marble",
]  # fmt: skip
OUTDOOR_MATERIALS = [
    "Solid acacia", "Solid teak", "Solid eucalyptus", "Powder-coated aluminium",
    "Galvanised steel", "Synthetic rattan", "Recycled plastic", "Concrete",
]  # fmt: skip
SECONDARY_MATERIALS = [
    "Steel", "Aluminium", "Bamboo", "Tempered glass", "Brass", "Rope", "Cane", "Cork",
    "Leather", "Marble", "", "",
]  # fmt: skip
UPHOLSTERY = [
    "Linen blend", "Polyester", "Velvet", "Wool blend", "Leather", "Bouclé", "Cotton",
    "Chenille", "Corduroy", "Faux leather", "Recycled polyester",
]  # fmt: skip
OUTDOOR_UPHOLSTERY = ["Olefin", "Acrylic", "Solution-dyed polyester"]
FINISHES = ["Matte lacquer", "Gloss lacquer", "Oiled", "Waxed", "Stained", "Whitewashed",
            "Natural", "Brushed", "Distressed", "Painted"]
STYLES = [
    "Scandinavian", "Modern", "Industrial", "Rustic", "Minimalist", "Mid-century",
    "Bohemian", "Japandi", "Art Deco", "Coastal", "Farmhouse", "Traditional", "Contemporary",
]  # fmt: skip
BRANDS = ["BoxOps", "BoxOps Home", "BoxOps Kids", "Nordhem", "Lindvik", "Ekdal Studio"]
COLORS = [
    # (colour name, colour family)
    ("Snow white", "White"), ("Ivory", "White"), ("Off-white", "White"), ("Cream", "White"),
    ("Charcoal", "Grey"), ("Light grey", "Grey"), ("Slate", "Grey"), ("Concrete grey", "Grey"),
    ("Natural oak", "Brown"), ("Walnut", "Brown"), ("Chestnut", "Brown"), ("Teak", "Brown"),
    ("Espresso", "Brown"), ("Caramel", "Brown"),
    ("Sand", "Beige"), ("Oatmeal", "Beige"), ("Linen", "Beige"), ("Taupe", "Beige"),
    ("Forest green", "Green"), ("Sage", "Green"), ("Olive", "Green"), ("Emerald", "Green"),
    ("Midnight blue", "Blue"), ("Navy", "Blue"), ("Sky blue", "Blue"), ("Denim", "Blue"),
    ("Petrol blue", "Blue"),
    ("Jet black", "Black"), ("Matte black", "Black"), ("Graphite", "Black"),
    ("Flash pink", "Pink"), ("Blush", "Pink"), ("Dusty rose", "Pink"),
    ("Terracotta", "Orange"), ("Burnt orange", "Orange"), ("Rust", "Orange"),
    ("Mustard", "Yellow"), ("Ochre", "Yellow"), ("Lemon", "Yellow"),
    ("Burgundy", "Red"), ("Brick red", "Red"), ("Cherry", "Red"),
    ("Lavender", "Purple"), ("Plum", "Purple"), ("Aubergine", "Purple"),
    ("Teal", "Turquoise"), ("Aqua", "Turquoise"),
    ("Brushed brass", "Gold"), ("Champagne", "Gold"), ("Chrome", "Silver"),
]  # fmt: skip
CARE = {
    "wood": "Wipe clean with a damp cloth, then dry with a clean cloth. Avoid direct heat.",
    "metal": "Wipe clean with a damp cloth and mild soap. Dry thoroughly to prevent marks.",
    "fabric": "Vacuum regularly. Spot clean with a damp cloth; removable covers are washable at 40°C.",
    "outdoor": "Rinse with water and mild soap. Store or cover during winter.",
    "stone": "Wipe with a soft damp cloth. Use coasters; avoid acidic cleaners.",
}
STATUS_WEIGHTS = {"active": 0.9, "draft": 0.04, "discontinued": 0.06}


class Command(BaseCommand):
    help = "Add fake furniture to the catalog. Each run adds new products."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--count", type=int, default=1000, help="products to create (default: 1000)")

    @transaction.atomic
    def handle(self, *args: Any, **options: Any) -> None:
        fake = Faker("sv_SE")  # Swedish names, for the IKEA feel
        count = options["count"]
        # Cycle through every type first so each one is represented, then shuffle the order.
        items = [FURNITURE[i % len(FURNITURE)] for i in range(count)]
        fake.random.shuffle(items)
        products = [Product(**build_product(fake, item)) for item in items]
        Product.objects.bulk_create(products, batch_size=500)
        self.stdout.write(self.style.SUCCESS(f"Created {count} products."))


def care_for(material: str, upholstery: str, usage: str) -> str:
    m = material.lower()
    if usage == Product.Usage.OUTDOOR:
        return CARE["outdoor"]
    if upholstery:
        return CARE["fabric"]
    if any(x in m for x in ("steel", "aluminium")):
        return CARE["metal"]
    if any(x in m for x in ("marble", "concrete")):
        return CARE["stone"]
    return CARE["wood"]


def build_product(fake: Faker, item: dict[str, Any]) -> dict[str, Any]:
    def between(key: str) -> Decimal:
        low, high = item[key]
        return Decimal(fake.pyfloat(min_value=low, max_value=high, right_digits=1)).quantize(Decimal("0.1"))

    usage = Product.Usage(item.get("usage", "indoor"))
    outdoor = usage == Product.Usage.OUTDOOR
    if usage == Product.Usage.BOTH:
        material = fake.random_element(INDOOR_MATERIALS + OUTDOOR_MATERIALS)
    else:
        material = fake.random_element(OUTDOOR_MATERIALS if outdoor else INDOOR_MATERIALS)
    upholstery = ""
    if item.get("upholstered"):
        upholstery = fake.random_element(OUTDOOR_UPHOLSTERY if outdoor else UPHOLSTERY)
    secondary = fake.random_element([m for m in SECONDARY_MATERIALS if m != material])
    style = fake.random_element(STYLES)
    room = fake.random_element(item["rooms"])
    color_name, color_family = fake.random_element(COLORS)
    assembly = fake.boolean(chance_of_getting_true=75)
    kind = item["type"].lower()
    article = "an" if style[0] in "AEIOU" else "a"
    status = fake.random.choices(list(STATUS_WEIGHTS), weights=list(STATUS_WEIGHTS.values()))[0]

    name = f"{fake.last_name()} {item['type']}"
    sku = fake.unique.bothify("???-######", letters="ABCDEFGHJKLMNPQRSTUVWXYZ")
    slug = slugify(f"{name}-{sku}")
    width, depth, height = between("width"), between("depth"), between("height")

    cover = f" It is upholstered in {upholstery.lower()}." if upholstery else ""
    detail = f" Details in {secondary.lower()}." if secondary else ""
    build = "Assembly is required." if assembly else "It is delivered fully assembled."
    finish = "Powder-coated" if "powder-coated" in material.lower() else fake.random_element(FINISHES)

    return {
        "sku": sku,
        "name": name,
        "slug": slug,
        "category": item["category"],
        "sub_category": item.get("plural", f"{item['type']}s"),
        "style": style,
        "brand": fake.random_element(BRANDS),
        "room_type": room,
        "short_description": f"{style} {kind} in {material.lower()}, {color_name.lower()}.",
        "long_description": (
            f"The {name} is {article} {style.lower()} {kind} for the {room.lower()}, made of "
            f"{material.lower()} with a {finish.lower()} finish in {color_name.lower()}.{cover}"
            f"{detail} It measures {width} cm wide, {depth} cm deep and {height} cm high. {build}"
        ),
        "width_cm": width,
        "depth_cm": depth,
        "height_cm": height,
        "seat_height_cm": between("seat") if "seat" in item else None,
        "weight_kg": between("weight"),
        "max_load_kg": between("load"),
        "primary_material": material,
        "secondary_material": secondary,
        "finish": finish,
        "color_name": color_name,
        "color_family": color_family,
        "upholstery_material": upholstery,
        "assembly_required": assembly,
        "estimated_assembly_minutes": fake.random_int(10, 180, step=5) if assembly else None,
        # example.com is a placeholder: these PDFs do not exist.
        "instructions_url": f"https://example.com/instructions/{slug}.pdf" if assembly else "",
        "seating_capacity": fake.random_element(item["seats"]) if "seats" in item else None,
        "indoor_outdoor": usage,
        "care_instructions": care_for(material, upholstery, usage),
        "warranty_months": fake.random_element([12, 24, 36, 60, 120, 300]),
        "price": Decimal(fake.random_int(*item["price"])) + fake.random_element(
            [Decimal("0.99"), Decimal("0.95"), Decimal("0.00"), Decimal("0.49")]
        ),
        "stock_quantity": 0 if fake.boolean(chance_of_getting_true=10) else fake.random_int(1, 300),
        "lead_time_days": fake.random_int(1, 42),
        "status": status,
    }
