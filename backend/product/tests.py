from io import StringIO

from django.core.management import call_command
from django.urls import reverse
from rest_framework.test import APITestCase

from .models import Product


class SeedProductsTests(APITestCase):
    def test_creates_valid_products(self):
        call_command("seed_products", count=20, stdout=StringIO())

        self.assertEqual(Product.objects.count(), 20)
        for product in Product.objects.all():
            product.full_clean()
            self.assertEqual(bool(product.instructions_url), product.assembly_required)

    def test_can_run_more_than_once(self):
        call_command("seed_products", count=10, stdout=StringIO())
        call_command("seed_products", count=10, stdout=StringIO())
        self.assertEqual(Product.objects.count(), 20)


class ProductApiTests(APITestCase):
    def test_create_and_list(self):
        body = {"sku": "T-1", "name": "Table", "slug": "table", "category": "Tables", "price": "99.99"}
        self.assertEqual(self.client.post(reverse("product-list"), body, format="json").status_code, 201)

        product = self.client.get(reverse("product-list")).json()[0]
        self.assertEqual(product["currency"], "USD")
        self.assertEqual(product["status"], "active")
        self.assertNotIn("id", product)
