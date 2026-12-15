"""The three tools of the agent. Pydantic validates everything the model sends."""

import json
from typing import Any, Literal, Self

from langchain_core.tools import ToolException, tool
from pydantic import BaseModel, ConfigDict, Field, model_validator

from product.models import Product
from product.serializers import ProductSerializer

from .models import Message

MAX_RESULTS = 10


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SearchProduct(Strict):
    category: str | None = None
    sub_category: str | None = None
    room_type: str | None = None
    style: str | None = None
    color_family: str | None = None
    material: str | None = Field(None, description="Part of the main material, such as 'oak'")
    name: str | None = Field(None, description="Part of the product name")
    indoor_outdoor: Literal["indoor", "outdoor", "both"] | None = None
    min_price: float | None = Field(None, ge=0)
    max_price: float | None = Field(None, ge=0)
    max_width_cm: float | None = Field(None, gt=0)
    max_depth_cm: float | None = Field(None, gt=0)
    max_height_cm: float | None = Field(None, gt=0)
    min_weight_kg: float | None = Field(None, ge=0)
    max_weight_kg: float | None = Field(None, gt=0)
    min_seating_capacity: int | None = Field(None, ge=1)
    in_stock: bool = Field(True, description="Only products that are in stock")


# Search field -> Django lookup
LOOKUPS = {
    "category": "category__iexact",
    "sub_category": "sub_category__iexact",
    "room_type": "room_type__iexact",
    "style": "style__iexact",
    "color_family": "color_family__iexact",
    "material": "primary_material__icontains",
    "name": "name__icontains",
    "indoor_outdoor": "indoor_outdoor",
    "min_price": "price__gte",
    "max_price": "price__lte",
    "max_width_cm": "width_cm__lte",
    "max_depth_cm": "depth_cm__lte",
    "max_height_cm": "height_cm__lte",
    "min_weight_kg": "weight_kg__gte",
    "max_weight_kg": "weight_kg__lte",
    "min_seating_capacity": "seating_capacity__gte",
}

SUMMARY_FIELDS = [
    "sku", "name", "sub_category", "room_type", "style", "color_name", "primary_material",
    "width_cm", "depth_cm", "height_cm", "weight_kg", "price", "currency", "stock_quantity",
]  # fmt: skip


def active_products():
    return Product.objects.filter(status=Product.Status.ACTIVE)


@tool(args_schema=SearchProduct)
def search_product(in_stock: bool = True, **filters: Any) -> str:
    """Search the furniture catalog. Every filter is optional and a product must match all the
    filters given. Returns the number of matches and the cheapest ones."""
    products = active_products().filter(
        **{LOOKUPS[name]: value for name, value in filters.items() if value is not None}
    )
    if in_stock:
        products = products.filter(stock_quantity__gt=0)

    return json.dumps(
        {
            "total": products.count(),
            "products": list(products.order_by("price", "id").values(*SUMMARY_FIELDS)[:MAX_RESULTS]),
        },
        default=str,
        ensure_ascii=False,
    )


class GetProductDetails(Strict):
    sku: str


@tool(args_schema=GetProductDetails)
def get_product_details(sku: str) -> str:
    """Get everything known about one product: description, materials, assembly, care, warranty,
    delivery time..."""
    product = active_products().filter(sku__iexact=sku).first()
    if product is None:
        raise ToolException(f"No product has the SKU {sku}.")
    return json.dumps(ProductSerializer(product).data, ensure_ascii=False)


class FormField(Strict):
    name: str = Field(min_length=1, description="Unique identifier, such as 'max_width'")
    label: str = Field(min_length=1)
    type: Literal["text", "number", "select"]
    options: list[str] = Field(default=[], description="Choices, only for 'select'")
    unit: str | None = Field(None, description="Such as 'cm' or 'USD'")
    required: bool = False

    @model_validator(mode="after")
    def check_options(self) -> Self:
        if (self.type == "select") != bool(self.options):
            raise ValueError("options are required for 'select' and only allowed there")
        return self


class Respond(Strict):
    type: Literal["text", "yes_no", "choice_product", "form"]
    text: str = Field(min_length=1, description="The message shown to the user, in plain text")
    product_skus: list[str] = Field(
        default=[], max_length=6, description="Products to choose from, only for 'choice_product'"
    )
    fields: list[FormField] = Field(
        default=[], max_length=6, description="Fields to fill in, only for 'form'"
    )

    goodbye: str | None = Field(
        None,
        min_length=1,
        description="Only for the 'yes_no' question asking if the user is happy with the product "
        "they chose. If they answer Yes, this message is shown and the conversation is closed.",
    )
    finished: bool = Field(
        False,
        description="Only for 'text'. True when the user accepts, in their own words, the product "
        "in your last 'goodbye' question. Your text is then the goodbye and the conversation is "
        "closed. False if they refuse, hesitate, ask something or add a condition.",
    )

    @model_validator(mode="after")
    def check_type(self) -> Self:
        if self.goodbye and self.type != "yes_no":
            raise ValueError("goodbye is only allowed for 'yes_no'")
        if self.finished and self.type != "text":
            raise ValueError("finished is only allowed for 'text'")
        if (self.type == "choice_product") != bool(self.product_skus):
            raise ValueError("product_skus is required for 'choice_product' and only allowed there")
        if (self.type == "form") != bool(self.fields):
            raise ValueError("fields is required for 'form' and only allowed there")
        if len({field.name for field in self.fields}) != len(self.fields):
            raise ValueError("every field needs a different name")
        return self


@tool(args_schema=Respond, response_format="content_and_artifact")
def respond(
    type: str,
    text: str,
    product_skus: list[str] = [],
    fields: list[FormField] = [],
    goodbye: str | None = None,
    finished: bool = False,
) -> tuple[str, tuple[str, dict[str, Any]]]:
    """Answer the user. This ends your turn, so call it once you have all you need.

    - text: a plain answer.
    - yes_no: a question, shown with a Yes and a No button.
    - choice_product: products shown as cards, for the user to choose one.
    - form: a short form, to ask for several details at once.
    """
    content: dict[str, Any] = {"text": text}
    message_type = Message.Type.CHOICE_CARD if type == "choice_product" else Message.Type(type)

    if type == "choice_product":
        found = {p.sku: p for p in active_products().filter(sku__in=product_skus)}
        if unknown := [sku for sku in product_skus if sku not in found]:
            raise ToolException(f"No product has these SKUs: {', '.join(unknown)}.")
        products = [found[sku] for sku in dict.fromkeys(product_skus)]
        content["products"] = [dict(p) for p in ProductSerializer(products, many=True).data]
    elif type == "form":
        content["fields"] = [field.model_dump(exclude_defaults=True) for field in fields]
    elif goodbye:
        content["goodbye"] = goodbye
    elif finished:
        content["finished"] = True

    return "Shown to the user.", (message_type, content)


TOOLS = [search_product, get_product_details, respond]
