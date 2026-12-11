from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Agent, Inquiry, Property


class BaseTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.agent = Agent.objects.create(
            name="Test Agent", phone="+1 555 0100", email="agent@example.com"
        )
        cls.house = Property.objects.create(
            title="Test House", description="A test house.", price=500000,
            property_type="house", listing_type="sale", city="Austin",
            bedrooms=3, bathrooms=2, area_sqft=2000, agent=cls.agent,
            is_featured=True,
        )
        cls.flat = Property.objects.create(
            title="Test Flat", description="A test flat.", price=1500,
            property_type="apartment", listing_type="rent", city="Denver",
            bedrooms=1, bathrooms=1, area_sqft=700,
        )
        Property.objects.create(
            title="Hidden", description="Not available.", price=1,
            city="Austin", is_available=False,
        )

    def setUp(self):
        cache.clear()


class PageTests(BaseTestCase):
    def test_pages_load(self):
        for name in ["home", "property_list", "about", "contact"]:
            self.assertEqual(self.client.get(reverse(f"listings:{name}")).status_code, 200)

    def test_detail_and_404(self):
        self.assertContains(self.client.get(self.house.get_absolute_url()), "Test House")
        self.assertEqual(self.client.get("/properties/nope/").status_code, 404)
        hidden = Property.objects.get(title="Hidden")
        self.assertEqual(self.client.get(hidden.get_absolute_url()).status_code, 404)

    def test_seo_files(self):
        self.assertContains(self.client.get("/robots.txt"), "Sitemap:")
        self.assertContains(self.client.get("/sitemap.xml"), self.house.slug)


class FilterTests(BaseTestCase):
    def get(self, **params):
        return self.client.get(reverse("listings:property_list"), params)

    def test_filters(self):
        self.assertEqual(self.get(listing_type="rent").context["result_count"], 1)
        self.assertEqual(self.get(city="Austin").context["result_count"], 1)
        self.assertEqual(self.get(bedrooms="2").context["result_count"], 1)
        self.assertEqual(self.get(max_price="2000").context["result_count"], 1)

    def test_unknown_city_shows_empty_state(self):
        response = self.get(city="Atlantis")
        self.assertEqual(response.context["result_count"], 0)
        self.assertContains(response, "No properties match")

    def test_sort_price(self):
        props = list(self.get(sort="price_asc").context["properties"])
        self.assertEqual(props[0], self.flat)


class InquiryTests(BaseTestCase):
    url = reverse("listings:submit_inquiry")
    ajax = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}

    def data(self, **extra):
        base = {
            "name": "Test Person", "email": "test@example.com",
            "message": "I would like more details please.",
            "property_id": self.house.pk,
        }
        base.update(extra)
        return base

    def test_valid_inquiry_saved(self):
        response = self.client.post(self.url, self.data(), **self.ajax)
        self.assertTrue(response.json()["ok"])
        self.assertEqual(Inquiry.objects.get().property, self.house)

    def test_invalid_inquiry_returns_errors(self):
        response = self.client.post(self.url, self.data(email="bad"), **self.ajax)
        self.assertEqual(response.status_code, 400)
        self.assertIn("email", response.json()["errors"])
        self.assertFalse(Inquiry.objects.exists())

    def test_honeypot_blocks_bots(self):
        response = self.client.post(self.url, self.data(website="spam"), **self.ajax)
        self.assertTrue(response.json()["ok"])  # bot sees "success"
        self.assertFalse(Inquiry.objects.exists())

    @override_settings(INQUIRY_RATE_LIMIT=2)
    def test_rate_limit(self):
        for _ in range(2):
            self.assertEqual(self.client.post(self.url, self.data(), **self.ajax).status_code, 200)
        self.assertEqual(self.client.post(self.url, self.data(), **self.ajax).status_code, 429)

    def test_csrf_required(self):
        client = self.client_class(enforce_csrf_checks=True)
        self.assertEqual(client.post(self.url, self.data()).status_code, 403)
