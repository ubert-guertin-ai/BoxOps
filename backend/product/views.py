from typing import Any
from django.db.models import QuerySet
from django.http import HttpResponse
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from .images import draw_product
from .models import Product
from .serializers import ProductSerializer


class ProductViewSet(viewsets.ModelViewSet):
    queryset: QuerySet[Product] = Product.objects.all()
    serializer_class: type[ProductSerializer] = ProductSerializer
    lookup_field: str = "uuid"
    authentication_classes: list[Any] = []
    lookup_value_regex: str = (
        "[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
    )

    @action(detail=True)
    def image(self, request: Request, uuid: str) -> HttpResponse:
        """GET /api/products/<uuid>/image/, for the src of an <img>"""
        return HttpResponse(
            draw_product(self.get_object()),
            content_type="image/svg+xml",
            headers={"Cache-Control": "max-age=3600"},
        )
