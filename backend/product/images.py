"""Draws a product as an SVG, from its type, dimensions, colour and materials.

Nothing is stored: the same product always gives the same picture. To support a new kind of
furniture, write a draw_xxx function and add it to SHAPES.
"""

from collections.abc import Callable
from random import Random

from .models import Product

WIDTH, HEIGHT = 400, 300
FLOOR = 258
MAX_W, MAX_H, MAX_SCALE = 310, 215, 3  # MAX_SCALE keeps small furniture looking small

COLORS = {
    "snow white": "#f8f8f6", "ivory": "#f6f0dc", "off-white": "#f1eee6", "cream": "#f3e7c9",
    "charcoal": "#43474b", "light grey": "#c3c6c8", "slate": "#66727c", "concrete grey": "#9a9a96",
    "natural oak": "#c79f6b", "walnut": "#6f4a30", "chestnut": "#85492f", "teak": "#a9713f",
    "espresso": "#46302a", "caramel": "#b9783f", "sand": "#d8c3a0", "oatmeal": "#d9cdb8",
    "linen": "#e3d8c4", "taupe": "#95877a", "forest green": "#2f5a3f", "sage": "#9caf8c",
    "olive": "#75783f", "emerald": "#1f7f5c", "midnight blue": "#22304f", "navy": "#283c66",
    "sky blue": "#8fc0de", "denim": "#4f719a", "petrol blue": "#1f5566", "jet black": "#232323",
    "matte black": "#303030", "graphite": "#4b4c4f", "flash pink": "#f0509a", "blush": "#ebbfba",
    "dusty rose": "#c48e8e", "terracotta": "#c5694a", "burnt orange": "#c65a22", "rust": "#a0472a",
    "mustard": "#d5a52f", "ochre": "#c4872f", "lemon": "#f1dc55", "burgundy": "#6f2336",
    "brick red": "#a43f35", "cherry": "#b0243a", "lavender": "#b5a4d3", "plum": "#6d3a62",
    "aubergine": "#4a2b48", "teal": "#23807f", "aqua": "#7cc9c6", "brushed brass": "#b99a55",
    "champagne": "#dcc7a0", "chrome": "#b9bec3",
}  # fmt: skip
# Used for the colours that are not listed above
COLOR_FAMILIES = {
    "white": "#f5f3ee", "grey": "#92969a", "brown": "#8a5d3c", "beige": "#d8c8ad",
    "green": "#5c8562", "blue": "#42669a", "black": "#2b2b2b", "pink": "#dd9aa8",
    "orange": "#cc6a35", "yellow": "#dcb23e", "red": "#a5353a", "purple": "#7c5591",
    "turquoise": "#3d9c9a", "gold": "#c2a35f", "silver": "#b9bec3",
}  # fmt: skip
DEFAULT_COLOR = "#b08d66"
# Part of the material name -> colour. The first match wins.
MATERIALS = {
    "walnut": "#6f4a30", "oak": "#c79f6b", "pine": "#dcb981", "beech": "#d3a678",
    "ash": "#d9c3a0", "birch": "#e0c79d", "teak": "#a9713f", "acacia": "#96613a",
    "eucalyptus": "#a8714c", "mango": "#a87746", "reclaimed": "#87674a", "bamboo": "#d6b777",
    "rattan": "#bd925a", "cane": "#cfa870", "rope": "#cbb58f", "cork": "#bb8d5c",
    "brass": "#b99a55", "steel": "#737a80", "aluminium": "#a5abb0", "glass": "#b9d6da",
    "marble": "#e4e1dc", "concrete": "#9a9a96", "leather": "#8a5532", "plastic": "#80868a",
}  # fmt: skip
BACKGROUNDS = ["#dfe5e2", "#e6dfd5", "#dde2ea", "#e8ddd8", "#e2e3d6"]
OBJECT_COLORS = ["#c5694a", "#42669a", "#d5a52f", "#5c8562", "#f1eee6", "#6d3a62"]


def shade(color: str, amount: float) -> str:
    """Mix a colour with black (amount < 0) or white (amount > 0)."""
    target = 255 if amount > 0 else 0
    channels = (int(color[i : i + 2], 16) for i in (1, 3, 5))
    return "#" + "".join(f"{round(c + (target - c) * abs(amount)):02x}" for c in channels)


def material_color(material: str) -> str | None:
    name = material.lower()
    return next((color for key, color in MATERIALS.items() if key in name), None)


class Canvas:
    """Collects SVG shapes. x, y, w and h are the box the furniture must fill, in pixels."""

    def __init__(self, product: Product, on_wall: bool, long_side: bool) -> None:
        width = max(float((product.depth_cm if long_side else product.width_cm) or 100), 1)
        height = max(float(product.height_cm or 80), 1)
        scale = min(MAX_W / width, MAX_H / height, MAX_SCALE)
        self.w = max(width * scale, 40)
        self.h = max(height * scale, 10)
        self.x = (WIDTH - self.w) / 2
        self.y = (HEIGHT - self.h) / 2 if on_wall else FLOOR - self.h
        self.on_wall = on_wall

        self.random = Random(str(product.uuid))
        self.seats = product.seating_capacity or 1
        self.body = (
            COLORS.get(product.color_name.lower())
            or COLOR_FAMILIES.get(product.color_family.lower())
            or material_color(product.primary_material)
            or DEFAULT_COLOR
        )
        # Legs and handles: the frame of a sofa, or the second material of the others
        frame = product.primary_material if product.upholstery_material else product.secondary_material
        self.accent = material_color(frame) or shade(self.body, -0.35)
        self.shapes: list[str] = []

    def add(self, tag: str, fill: str, **attributes: float | str) -> None:
        values = {k: f"{v:.1f}" if isinstance(v, float) else v for k, v in attributes.items()}
        attrs = " ".join(f'{k}="{v}"' for k, v in values.items())
        self.shapes.append(f'<{tag} {attrs} fill="{fill}" stroke="{shade(fill, -0.3)}"/>')

    def rect(self, x: float, y: float, w: float, h: float, fill: str, r: float = 2) -> None:
        self.add("rect", fill, x=x, y=y, width=max(w, 1), height=max(h, 1), rx=r)

    def circle(self, x: float, y: float, r: float, fill: str) -> None:
        self.add("circle", fill, cx=x, cy=y, r=r)

    def polygon(self, points: list[tuple[float, float]], fill: str) -> None:
        self.add("polygon", fill, points=" ".join(f"{x:.1f},{y:.1f}" for x, y in points))

    def curve(self, d: str, color: str, width: float) -> None:
        self.shapes.append(
            f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width:.1f}" stroke-linecap="round"/>'
        )

    def legs(self, top: float, color: str, inset: float = 6, width: float = 8) -> None:
        """Two legs from `top` to the floor, straight or tapered."""
        bottom = self.y + self.h
        splay = self.random.choice([0, 0, 5])
        left, right = self.x + inset, self.x + self.w - inset
        for x, side in ((left, 1), (right, -1)):
            foot = x - side * splay
            self.polygon(
                [(x, top), (x + side * width, top), (foot + side * width * 0.6, bottom), (foot, bottom)],
                color,
            )

    def to_svg(self) -> str:
        background = self.random.choice(BACKGROUNDS)
        scene = f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{background}"/>'
        if not self.on_wall:
            scene += (
                f'<rect y="{FLOOR - 22}" width="{WIDTH}" height="{HEIGHT - FLOOR + 22}" '
                f'fill="{shade(background, -0.1)}"/>'
                f'<ellipse cx="{WIDTH // 2}" cy="{FLOOR}" rx="{self.w / 2 + 12:.1f}" ry="7" '
                f'fill="{shade(background, -0.25)}"/>'
            )
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" '
            f'width="{WIDTH}" height="{HEIGHT}">{scene}'
            f'<g stroke-width="1.5" stroke-linejoin="round">{"".join(self.shapes)}</g></svg>'
        )


# Tables


def draw_table(c: Canvas) -> None:
    top = min(max(c.h * 0.08, 8), 14)
    if c.random.random() < 0.25:  # central foot
        middle = c.x + c.w / 2
        c.rect(middle - 6, c.y + top, 12, c.h - top - 6, c.accent)
        c.rect(middle - c.w * 0.22, c.y + c.h - 7, c.w * 0.44, 7, c.accent, 3)
    else:
        c.rect(c.x + 14, c.y + top, c.w - 28, top, shade(c.body, -0.15))
        c.legs(c.y + top, c.accent, inset=10)
    c.rect(c.x, c.y, c.w, top, c.body, 3)


def draw_desk(c: Canvas) -> None:
    c.legs(c.y + 10, c.accent)
    drawers_w, drawer_h = c.w * 0.3, c.h * 0.2
    x = c.x + c.w - drawers_w - 14 if c.random.random() < 0.5 else c.x + 14
    for i in range(c.random.choice([1, 2, 3])):
        y = c.y + 10 + i * drawer_h
        c.rect(x, y, drawers_w, drawer_h, shade(c.body, -0.08))
        c.rect(x + drawers_w / 2 - 8, y + drawer_h / 2 - 2, 16, 4, c.accent)
    c.rect(c.x, c.y, c.w, 10, c.body, 3)


def draw_standing_desk(c: Canvas) -> None:
    bottom = c.y + c.h
    for x in (c.x + c.w * 0.18, c.x + c.w * 0.82):
        c.rect(x - 8, c.y + 10, 16, c.h * 0.5, c.accent)
        c.rect(x - 5, c.y + c.h * 0.5, 10, c.h * 0.5 - 6, shade(c.accent, 0.2))
        c.rect(x - 24, bottom - 7, 48, 7, c.accent, 3)
    c.rect(c.x + c.w * 0.18, c.y + 14, c.w * 0.64, 7, c.accent)
    c.rect(c.x, c.y, c.w, 11, c.body, 3)
    c.rect(c.x + c.w - 34, c.y + 11, 18, 5, "#2b2b2b")  # height control


# Chairs


def draw_chair(c: Canvas) -> None:
    seat = c.y + c.h * 0.52
    c.legs(seat, c.accent, inset=5, width=9)
    back_h = c.h * 0.36
    c.rect(c.x + 5, c.y, 8, seat - c.y, c.accent)
    c.rect(c.x + c.w - 13, c.y, 8, seat - c.y, c.accent)
    style = c.random.choice(["solid", "slats", "bars"])
    if style == "solid":
        c.rect(c.x + 3, c.y, c.w - 6, back_h, c.body, 10)
    elif style == "slats":
        for i in range(3):
            c.rect(c.x + 5, c.y + i * back_h * 0.38, c.w - 10, back_h * 0.24, c.body, 4)
    else:
        for i in range(1, 5):
            c.rect(c.x + 8 + i * (c.w - 16) / 5 - 2, c.y + 8, 4, seat - c.y - 8, c.body)
        c.rect(c.x + 3, c.y, c.w - 6, 14, c.body, 5)
    c.rect(c.x, seat - 4, c.w, 13, c.body, 5)


def draw_office_chair(c: Canvas) -> None:
    middle, bottom, seat = c.x + c.w / 2, c.y + c.h, c.y + c.h * 0.56
    c.rect(middle - 5, seat, 10, c.h * 0.34, c.accent)
    base = bottom - 14
    c.polygon([(middle, base - 12), (c.x + c.w - 6, base), (c.x + c.w - 6, base + 5),
               (c.x + 6, base + 5), (c.x + 6, base)], c.accent)  # fmt: skip
    for x in (c.x + 8, middle, c.x + c.w - 8):
        c.circle(x, bottom - 5, 5, "#2b2b2b")
    c.rect(middle - 6, c.y + c.h * 0.3, 12, seat - c.y - c.h * 0.3, c.accent)
    c.rect(c.x + c.w * 0.12, c.y, c.w * 0.76, c.h * 0.46, c.body, 14)
    for x in (c.x, c.x + c.w - 9):
        c.rect(x, seat - c.h * 0.16, 9, c.h * 0.18, c.accent, 4)
    c.rect(c.x + 3, seat - 6, c.w - 6, 20, shade(c.body, 0.08), 9)


def draw_stool(c: Canvas) -> None:
    seat = c.y + c.h * 0.2
    c.rect(c.x + 4, c.y, c.w - 8, c.h * 0.13, c.body, 8)
    for x in (c.x + 12, c.x + c.w - 18):
        c.rect(x, c.y + c.h * 0.1, 6, seat - c.y, c.accent)
    c.legs(seat, c.accent, inset=8, width=8)
    c.rect(c.x + 8, c.y + c.h * 0.72, c.w - 16, 6, c.accent)
    c.rect(c.x, seat, c.w, 15, c.body, 7)


def draw_rocking_chair(c: Canvas) -> None:
    """Seen from the side, to show the rockers."""
    x, y, w, h = c.x, c.y, c.w, c.h
    seat, rail = y + h * 0.56, y + h * 0.92
    c.curve(f"M{x:.1f} {rail - 8:.1f} Q{x + w / 2:.1f} {y + h + 12:.1f} {x + w:.1f} {rail - 8:.1f}", c.accent, 7)
    c.curve(f"M{x + w * 0.28:.1f} {seat:.1f} L{x + w * 0.22:.1f} {rail:.1f}", c.accent, 7)
    c.curve(f"M{x + w * 0.8:.1f} {seat:.1f} L{x + w * 0.84:.1f} {rail:.1f}", c.accent, 7)
    c.curve(f"M{x + w * 0.2:.1f} {y + h * 0.36:.1f} H{x + w * 0.86:.1f} V{seat:.1f}", c.accent, 7)
    c.polygon([(x + w * 0.02, y), (x + w * 0.14, y), (x + w * 0.34, seat), (x + w * 0.2, seat)], c.body)
    c.rect(x + w * 0.2, seat - 5, w * 0.68, 13, c.body, 5)


def draw_lounge_chair(c: Canvas) -> None:
    """Seen from the side: a tilted back and a long seat."""
    h = max(c.h, 70)
    x, y, w = c.x, c.y + c.h - h, c.w
    seat = y + h * 0.6
    for start, end in ((0.36, 0.26), (0.86, 0.94)):
        c.curve(f"M{x + w * start:.1f} {seat:.1f} L{x + w * end:.1f} {y + h - 3:.1f}", c.accent, 7)
    c.polygon([(x, y), (x + w * 0.1, y - 3), (x + w * 0.42, seat), (x + w * 0.3, seat + 8)], c.body)
    c.rect(x + w * 0.3, seat - 4, w * 0.7, 14, c.body, 6)


def draw_ottoman(c: Canvas) -> None:
    c.legs(c.y + c.h * 0.75, c.accent, inset=12)
    c.rect(c.x, c.y + c.h * 0.18, c.w, c.h * 0.66, c.body, 10)
    c.rect(c.x - 2, c.y, c.w + 4, c.h * 0.3, shade(c.body, 0.1), 10)


def draw_hammock_chair(c: Canvas) -> None:
    x, y, w, h = c.x, c.y, c.w, c.h
    middle, bar, seat = x + w / 2, y + h * 0.18, y + h * 0.6
    c.curve(f"M{middle:.1f} 0 V{y:.1f} M{middle:.1f} {y:.1f} L{x + 8:.1f} {bar:.1f} "
            f"M{middle:.1f} {y:.1f} L{x + w - 8:.1f} {bar:.1f}", "#a08a68", 3)  # fmt: skip
    for i in range(5):
        top, low = x + 8 + i * (w - 16) / 4, x + w * 0.1 + i * w * 0.2
        c.curve(f"M{top:.1f} {bar:.1f} L{low:.1f} {seat:.1f}", "#a08a68", 2)
    d = (f"M{x:.1f} {seat - h * 0.12:.1f} Q{middle:.1f} {seat + h * 0.06:.1f} {x + w:.1f} {seat - h * 0.12:.1f} "
         f"Q{x + w * 0.9:.1f} {y + h * 0.9:.1f} {middle:.1f} {y + h * 0.9:.1f} "
         f"Q{x + w * 0.1:.1f} {y + h * 0.9:.1f} {x:.1f} {seat - h * 0.12:.1f}Z")  # fmt: skip
    c.add("path", c.body, d=d)
    c.rect(x, bar - 4, w, 8, c.accent, 4)


# Sofas


def draw_sofa(c: Canvas) -> None:
    """Also used for armchairs, with a single seat."""
    x, y, w, h = c.x, c.y, c.w, c.h
    arm = min(w * 0.14, 30)
    seat, base = y + h * 0.48, y + h * 0.66
    inner = w - 2 * arm
    # A corner sofa can have 6 seats, which are not all on the front
    cushions = min(c.seats, 4)
    cushion = inner / cushions
    c.legs(y + h * 0.85, c.accent, inset=14)
    c.rect(x + arm / 2, y, w - arm, h * 0.7, shade(c.body, -0.12), 12)
    for i in range(cushions):
        c.rect(x + arm + i * cushion, y + h * 0.1, cushion, h * 0.42, c.body, 9)
    c.rect(x + 4, base, w - 8, h * 0.23, shade(c.body, -0.08), 4)
    for i in range(cushions):
        c.rect(x + arm + i * cushion, seat, cushion, h * 0.2, shade(c.body, 0.1), 7)
    for side in (x, x + w - arm):
        c.rect(side, y + h * 0.28, arm, h * 0.62, c.body, 10)
    if c.random.random() < 0.5:  # throw pillow
        size = min(h * 0.3, cushion * 0.6)
        c.rect(x + arm + 5, seat - size + 5, size, size, c.random.choice(OBJECT_COLORS), 6)


def draw_corner_sofa(c: Canvas) -> None:
    draw_sofa(c)
    w, h = c.w * 0.32, c.h * 0.46
    x = c.x if c.random.random() < 0.5 else c.x + c.w - w
    y = c.y + c.h * 0.48
    c.rect(x, y + h * 0.3, w, h * 0.75, c.body, 6)
    c.rect(x, y, w, h * 0.45, shade(c.body, 0.1), 9)


# Beds


def draw_mattress(c: Canvas, x: float, y: float, w: float, h: float) -> None:
    c.rect(x, y, w, h, "#f7f5f0", 6)


def draw_bed(c: Canvas) -> None:
    x, y, w, h = c.x, c.y, c.w, c.h
    c.legs(y + h * 0.8, c.accent, inset=8, width=10)
    c.rect(x, y, w, h * 0.8, c.body, 8)
    if c.random.random() < 0.5:  # panelled headboard
        for i in range(1, 5):
            c.rect(x + i * w / 5 - 1, y + 4, 2, h * 0.4, shade(c.body, -0.15), 0)
    pillows = 2 if w > h * 1.2 else 1
    pillow = (w - 24) / pillows
    for i in range(pillows):
        c.rect(x + 12 + i * pillow + 4, y + h * 0.3, pillow - 8, h * 0.22, "#ffffff", 9)
    draw_mattress(c, x + 6, y + h * 0.46, w - 12, h * 0.26)
    c.rect(x + 3, y + h * 0.52, w - 6, h * 0.2, c.random.choice(OBJECT_COLORS), 6)
    c.rect(x, y + h * 0.7, w, h * 0.17, c.body, 4)


def draw_bunk_bed(c: Canvas) -> None:
    x, y, w, h = c.x, c.y, c.w, c.h
    for top in (y + h * 0.2, y + h * 0.68):
        draw_mattress(c, x + 8, top, w - 16, h * 0.09)
        c.rect(x + 14, top - h * 0.04, w * 0.25, h * 0.06, "#ffffff", 5)
        c.rect(x + 4, top + h * 0.07, w - 8, h * 0.08, c.body)
    c.rect(x + 4, y + h * 0.08, w - 8, 7, c.body)
    for post in (x, x + w - 9):
        c.rect(post, y, 9, h, c.body)
    ladder = x + w * 0.68
    for i in range(6):
        c.rect(ladder, y + h * (0.18 + i * 0.14), w * 0.2, 5, c.accent)
    for side in (ladder - 3, ladder + w * 0.2 - 3):
        c.rect(side, y + h * 0.08, 6, h * 0.92, c.accent)


def draw_daybed(c: Canvas) -> None:
    x, y, w, h = c.x, c.y, c.w, c.h
    c.legs(y + h * 0.8, c.accent, inset=3, width=10)
    c.rect(x, y, w, h * 0.5, shade(c.body, -0.1), 6)
    for i in range(3):
        c.rect(x + 14 + i * (w - 28) / 3, y + h * 0.16, (w - 28) / 3 - 5, h * 0.36,
               c.random.choice(OBJECT_COLORS), 8)  # fmt: skip
    draw_mattress(c, x + 8, y + h * 0.48, w - 16, h * 0.22)
    c.rect(x, y + h * 0.68, w, h * 0.16, c.body, 3)
    for side in (x, x + w - 12):
        c.rect(side, y + h * 0.1, 12, h * 0.74, c.body, 4)


def draw_crib(c: Canvas) -> None:
    x, y, w, h = c.x, c.y, c.w, c.h
    draw_mattress(c, x + 8, y + h * 0.56, w - 16, h * 0.16)
    bars = 13
    for i in range(1, bars):
        c.rect(x + i * w / bars - 2.5, y + 8, 5, h * 0.74, c.body)
    c.rect(x, y + h * 0.76, w, 10, c.body)
    c.rect(x, y + 4, w, 10, c.body, 4)
    for side in (x, x + w - 10):
        c.rect(side, y, 10, h, c.body, 4)


# Storage


def draw_books(c: Canvas, x: float, bottom: float, w: float, h: float) -> None:
    """Fill part of a shelf with books. h is the free height above the shelf."""
    end = x + w * c.random.uniform(0.45, 0.95)
    while True:
        width = c.random.uniform(6, 11)
        if x + width > end:
            return
        height = h * c.random.uniform(0.55, 0.85)
        c.rect(x, bottom - height, width, height, c.random.choice(OBJECT_COLORS), 1)
        x += width


def draw_bookcase(c: Canvas) -> None:
    c.rect(c.x, c.y, c.w, c.h, c.body, 3)
    shelves = max(3, round(c.h / 45))
    columns = 2 if c.w > 130 else 1
    cell_w, cell_h = (c.w - 7) / columns, (c.h - 7) / shelves
    for row in range(shelves):
        for column in range(columns):
            x, y = c.x + 7 + column * cell_w, c.y + 7 + row * cell_h
            c.rect(x, y, cell_w - 7, cell_h - 7, shade(c.body, -0.3), 0)
            if c.random.random() < 0.8:
                draw_books(c, x + 3, y + cell_h - 7, cell_w - 13, cell_h - 7)


def draw_doors(c: Canvas, x: float, y: float, w: float, h: float, count: int) -> None:
    door = w / count
    for i in range(count):
        left = x + i * door
        c.rect(left + 1, y, door - 2, h, shade(c.body, 0.06))
        c.rect(left + 8, y + 8, door - 16, h - 16, c.body)
        # Handles of a pair of doors are next to each other
        handle = left + door - 7 if i % 2 == 0 else left + 3
        size = min(h * 0.2, 34)
        c.rect(handle, y + h / 2 - size / 2, 4, size, c.accent)


def draw_drawers(c: Canvas, x: float, y: float, w: float, h: float, rows: int, columns: int = 1) -> None:
    drawer_w, drawer_h = w / columns, h / rows
    knobs = c.random.random() < 0.5
    for row in range(rows):
        for column in range(columns):
            left, top = x + column * drawer_w, y + row * drawer_h
            c.rect(left + 2, top + 2, drawer_w - 4, drawer_h - 4, shade(c.body, 0.06))
            middle = left + drawer_w / 2
            if knobs:
                c.circle(middle, top + drawer_h / 2, 4, c.accent)
            else:
                c.rect(middle - 13, top + drawer_h / 2 - 2, 26, 5, c.accent)


def draw_wardrobe(c: Canvas) -> None:
    c.rect(c.x, c.y, c.w, c.h, c.body, 3)
    doors = min(max(round(c.w / 45), 2), 4)
    drawers_h = c.h * 0.2 if c.random.random() < 0.5 else 0
    draw_doors(c, c.x + 5, c.y + 6, c.w - 10, c.h - 16 - drawers_h, doors)
    if drawers_h:
        draw_drawers(c, c.x + 5, c.y + c.h - drawers_h - 8, c.w - 10, drawers_h, 1, 2)


def draw_chest(c: Canvas) -> None:
    """Chests of drawers and nightstands."""
    body_h = c.h * 0.88
    c.legs(c.y + body_h - 2, c.accent)
    c.rect(c.x + 3, c.y + 6, c.w - 6, body_h - 6, c.body)
    draw_drawers(c, c.x + 7, c.y + 11, c.w - 14, body_h - 15, max(2, round(c.h / 45)), 2 if c.w > 160 else 1)
    c.rect(c.x, c.y, c.w, 8, c.body, 3)


def draw_sideboard(c: Canvas) -> None:
    """Sideboards and TV benches: doors on the sides, drawers or a niche in the middle."""
    body_h = c.h * 0.8
    c.legs(c.y + body_h - 2, c.accent, inset=18)
    c.rect(c.x, c.y, c.w, body_h, c.body, 3)
    third, inner_h = (c.w - 12) / 3, body_h - 14
    top = c.y + 8
    draw_doors(c, c.x + 6, top, third, inner_h, 1)
    draw_doors(c, c.x + 6 + 2 * third, top, third, inner_h, 1)
    if c.random.random() < 0.5:
        draw_drawers(c, c.x + 6 + third, top, third, inner_h, 2 if inner_h < 70 else 3)
    else:
        c.rect(c.x + 8 + third, top, third - 4, inner_h, shade(c.body, -0.35), 0)
        draw_books(c, c.x + 12 + third, top + inner_h, third - 12, inner_h)


def draw_shoe_cabinet(c: Canvas) -> None:
    c.rect(c.x, c.y, c.w, c.h, c.body, 3)
    draw_drawers(c, c.x + 4, c.y + 8, c.w - 8, c.h - 14, max(2, round(c.h / 65)), 2 if c.w > 130 else 1)


def draw_wall_shelf(c: Canvas) -> None:
    board = min(max(c.h, 9), 14)
    bottom = c.y + c.h + 25
    for x in (c.x + c.w * 0.15, c.x + c.w * 0.85 - 6):
        c.rect(x, bottom, 6, 20, c.accent)
    draw_books(c, c.x + c.w * 0.08, bottom - board, c.w * 0.55, 60)
    pot = c.x + c.w * 0.8
    for dx, dy in ((-9, -34), (9, -34), (0, -43)):
        c.circle(pot + dx, bottom - board + dy, 11, "#5c8562")
    c.rect(pot - 12, bottom - board - 25, 24, 25, "#c5694a", 3)
    c.rect(c.x, bottom - board, c.w, board, c.body)


def draw_bathroom_cabinet(c: Canvas) -> None:
    c.rect(c.x, c.y, c.w, c.h, c.body, 3)
    if c.random.random() < 0.5:  # mirror doors
        doors = 2 if c.w > 100 else 1
        for i in range(doors):
            x, w = c.x + 5 + i * (c.w - 10) / doors, (c.w - 10) / doors
            c.rect(x + 1, c.y + 5, w - 2, c.h - 10, "#cfe0e4")
            c.curve(f"M{x + w * 0.25:.1f} {c.y + c.h * 0.5:.1f} L{x + w * 0.6:.1f} {c.y + c.h * 0.22:.1f}", "#ffffff", 4)
    else:
        draw_doors(c, c.x + 5, c.y + 5, c.w - 10, c.h - 10, 2 if c.w > 80 else 1)


def draw_storage_bench(c: Canvas) -> None:
    c.legs(c.y + c.h * 0.85, c.accent)
    c.rect(c.x + 3, c.y + c.h * 0.2, c.w - 6, c.h * 0.7, c.body)
    draw_drawers(c, c.x + 6, c.y + c.h * 0.28, c.w - 12, c.h * 0.58, 1, 3 if c.w > 200 else 2)
    c.rect(c.x, c.y, c.w, c.h * 0.22, c.random.choice(OBJECT_COLORS), 7)


def draw_garden_bench(c: Canvas) -> None:
    seat = c.y + c.h * 0.54
    c.legs(seat, c.accent, inset=4, width=10)
    for x in (c.x + 4, c.x + c.w - 13):
        c.rect(x, c.y, 9, seat - c.y, c.accent)
    for i in range(3):
        c.rect(c.x, c.y + 4 + i * c.h * 0.15, c.w, c.h * 0.1, c.body, 3)
    for x in (c.x - 2, c.x + c.w - 12):
        c.rect(x, c.y + c.h * 0.36, 14, 7, c.accent, 3)
    c.rect(c.x, seat - 3, c.w, 12, c.body, 3)


# Part of the sub-category, or else of the category -> drawing. The first match wins, so the
# most precise names come first ("sofa bed" before "bed").
SHAPES: dict[str, Callable[[Canvas], None]] = {
    "standing desk": draw_standing_desk,
    "desk": draw_desk,
    "office chair": draw_office_chair,
    "stool": draw_stool,
    "armchair": draw_sofa,
    "rocking": draw_rocking_chair,
    "lounge": draw_lounge_chair,
    "hammock": draw_hammock_chair,
    "ottoman": draw_ottoman,
    "corner sofa": draw_corner_sofa,
    "sofa": draw_sofa,
    "loveseat": draw_sofa,
    "bunk": draw_bunk_bed,
    "daybed": draw_daybed,
    "crib": draw_crib,
    "bed": draw_bed,
    "bookcase": draw_bookcase,
    "wardrobe": draw_wardrobe,
    "drawer": draw_chest,
    "nightstand": draw_chest,
    "tv bench": draw_sideboard,
    "sideboard": draw_sideboard,
    "shoe": draw_shoe_cabinet,
    "shel": draw_wall_shelf,  # shelf, shelves
    "bathroom cabinet": draw_bathroom_cabinet,
    "storage bench": draw_storage_bench,
    "bench": draw_garden_bench,
    "chair": draw_chair,
    "table": draw_table,
    "storage": draw_chest,
}
ON_WALL = {draw_wall_shelf, draw_bathroom_cabinet, draw_hammock_chair}
LONG_SIDE = {draw_daybed, draw_crib}  # seen from the side, so their depth is the width drawn


def draw_product(product: Product) -> str:
    names = (product.sub_category.lower(), product.category.lower())
    draw = next((shape for name in names for key, shape in SHAPES.items() if key in name), draw_table)
    canvas = Canvas(product, on_wall=draw in ON_WALL, long_side=draw in LONG_SIDE)
    draw(canvas)
    return canvas.to_svg()
