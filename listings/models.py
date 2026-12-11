from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class Agent(models.Model):
    name = models.CharField(max_length=120)
    photo = models.ImageField(upload_to="agents/", blank=True)
    phone = models.CharField(max_length=30)
    email = models.EmailField()
    bio = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def phone_digits(self):
        """Phone number with digits only (for tel: and WhatsApp links)."""
        return "".join(ch for ch in self.phone if ch.isdigit())


class PropertyQuerySet(models.QuerySet):
    def available(self):
        return self.filter(is_available=True)


class Property(models.Model):
    class PropertyType(models.TextChoices):
        HOUSE = "house", "House"
        APARTMENT = "apartment", "Apartment"
        PLOT = "plot", "Plot"
        COMMERCIAL = "commercial", "Commercial"

    class ListingType(models.TextChoices):
        SALE = "sale", "For Sale"
        RENT = "rent", "For Rent"

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField()
    price = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(0)]
    )
    property_type = models.CharField(
        max_length=20, choices=PropertyType.choices, default=PropertyType.HOUSE
    )
    listing_type = models.CharField(
        max_length=10, choices=ListingType.choices, default=ListingType.SALE
    )
    city = models.CharField(max_length=100, db_index=True)
    area = models.CharField("Neighborhood / area", max_length=120, blank=True)
    address = models.CharField(max_length=255, blank=True)
    bedrooms = models.PositiveSmallIntegerField(default=0)
    bathrooms = models.PositiveSmallIntegerField(default=0)
    area_sqft = models.PositiveIntegerField("Area (sq ft)", default=0)
    year_built = models.PositiveSmallIntegerField(null=True, blank=True)
    agent = models.ForeignKey(
        Agent,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="properties",
    )
    is_featured = models.BooleanField(default=False)
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = PropertyQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "properties"

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:200] or "property"
            slug, n = base, 2
            while Property.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{n}"
                n += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("listings:property_detail", kwargs={"slug": self.slug})

    @property
    def is_rent(self):
        return self.listing_type == self.ListingType.RENT

    @property
    def cover_image(self):
        """Cover image, falling back to the first image. Uses prefetched images if available."""
        images = list(self.images.all())
        for img in images:
            if img.is_cover:
                return img
        return images[0] if images else None


class PropertyImage(models.Model):
    property = models.ForeignKey(
        Property, on_delete=models.CASCADE, related_name="images"
    )
    image = models.ImageField(upload_to="properties/%Y/%m/")
    is_cover = models.BooleanField(default=False)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"Image {self.order} for {self.property}"


class Inquiry(models.Model):
    property = models.ForeignKey(
        Property,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="inquiries",
    )
    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)
    message = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "inquiries"

    def __str__(self):
        target = self.property.title if self.property else "General contact"
        return f"{self.name} - {target}"


class SiteSettings(models.Model):
    """Single-row table holding site-wide contact details."""

    site_name = models.CharField(max_length=100, default="Premier Estates")
    contact_email = models.EmailField(default="hello@example.com")
    contact_phone = models.CharField(max_length=30, default="+1 555 0100")
    whatsapp_number = models.CharField(
        max_length=30, default="+1 555 0100", help_text="Include country code."
    )
    address = models.CharField(
        max_length=255, default="100 Example Avenue, Suite 1, Sample City"
    )

    class Meta:
        verbose_name = "site settings"
        verbose_name_plural = "site settings"

    def __str__(self):
        return "Site settings"

    def save(self, *args, **kwargs):
        self.pk = 1  # enforce a single row
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        pass  # the single settings row cannot be deleted

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    @property
    def whatsapp_digits(self):
        return "".join(ch for ch in self.whatsapp_number if ch.isdigit())

    @property
    def phone_digits(self):
        return "".join(ch for ch in self.contact_phone if ch.isdigit())
