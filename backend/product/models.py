import uuid
from django.db import models


class Product(models.Model):
    """A piece of furniture in the catalog. Dimensions are in cm, weights in kg."""

    class Usage(models.TextChoices):
        INDOOR = "indoor", "Indoor"
        OUTDOOR = "outdoor", "Outdoor"
        BOTH = "both", "Indoor and outdoor"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        ACTIVE = "active", "Active"
        DISCONTINUED = "discontinued", "Discontinued"

    id = models.BigAutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)

    sku = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    category = models.CharField(max_length=100)
    sub_category = models.CharField(max_length=100, blank=True, default="")
    style = models.CharField(max_length=100, blank=True, default="")
    brand = models.CharField(max_length=120, blank=True, default="")
    room_type = models.CharField(max_length=100, blank=True, default="")
    short_description = models.CharField(max_length=500, blank=True, default="")
    long_description = models.TextField(blank=True, default="")

    # Dimensions (cm) & weight (kg)
    width_cm = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    depth_cm = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    height_cm = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    seat_height_cm = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    weight_kg = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    max_load_kg = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    # Materials & finish
    primary_material = models.CharField(max_length=120, blank=True, default="")
    secondary_material = models.CharField(max_length=120, blank=True, default="")
    finish = models.CharField(max_length=120, blank=True, default="")
    color_name = models.CharField(max_length=80, blank=True, default="")
    color_family = models.CharField(max_length=50, blank=True, default="")
    upholstery_material = models.CharField(max_length=120, blank=True, default="")

    # Assembly & usage
    assembly_required = models.BooleanField(default=False)
    estimated_assembly_minutes = models.PositiveIntegerField(null=True, blank=True)
    instructions_url = models.URLField(max_length=500, blank=True, default="")  # assembly PDF
    seating_capacity = models.PositiveIntegerField(null=True, blank=True)
    indoor_outdoor = models.CharField(max_length=30, choices=Usage, default=Usage.INDOOR)
    care_instructions = models.TextField(blank=True, default="")
    warranty_months = models.PositiveIntegerField(null=True, blank=True)

    # Commerce & status
    price = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default="USD")
    stock_quantity = models.PositiveIntegerField(default=0)
    lead_time_days = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=30, choices=Status, default=Status.ACTIVE)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.name
