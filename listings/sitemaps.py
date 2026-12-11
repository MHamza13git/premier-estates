from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Property


class StaticViewSitemap(Sitemap):
    priority = 0.6
    changefreq = "weekly"

    def items(self):
        return [
            "listings:home",
            "listings:property_list",
            "listings:about",
            "listings:contact",
        ]

    def location(self, item):
        return reverse(item)


class PropertySitemap(Sitemap):
    priority = 0.8
    changefreq = "daily"

    def items(self):
        return Property.objects.available()

    def lastmod(self, obj):
        return obj.created_at
