from django import forms
from django.db.models import Q

from .models import Inquiry, Property

SORT_CHOICES = [
    ("newest", "Newest"),
    ("price_asc", "Price: Low to High"),
    ("price_desc", "Price: High to Low"),
]

COUNT_CHOICES = [("", "Any")] + [(str(n), f"{n}+") for n in range(1, 6)]


class PropertyFilterForm(forms.Form):
    """GET form for the listings page. All fields optional."""

    q = forms.CharField(required=False, max_length=100, label="Keyword")
    # CharField + Select: an unknown city in the URL gives "no results"
    # instead of being silently ignored.
    city = forms.CharField(required=False, max_length=100, widget=forms.Select)
    property_type = forms.ChoiceField(
        required=False,
        choices=[("", "Any type")] + list(Property.PropertyType.choices),
        label="Property type",
    )
    listing_type = forms.ChoiceField(
        required=False,
        choices=[("", "Buy or rent")] + list(Property.ListingType.choices),
        label="Sale / Rent",
    )
    min_price = forms.DecimalField(required=False, min_value=0, label="Min price")
    max_price = forms.DecimalField(required=False, min_value=0, label="Max price")
    bedrooms = forms.ChoiceField(required=False, choices=COUNT_CHOICES, label="Beds")
    bathrooms = forms.ChoiceField(required=False, choices=COUNT_CHOICES, label="Baths")
    min_area = forms.IntegerField(required=False, min_value=0, label="Min area (sq ft)")
    sort = forms.ChoiceField(required=False, choices=SORT_CHOICES, label="Sort by")

    def __init__(self, *args, cities=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["city"].widget.choices = [("", "Any city")] + [(c, c) for c in cities]

    def filter_queryset(self, qs):
        # Apply every valid filter; invalid values (e.g. "abc" as a price)
        # are ignored and reported in the template.
        self.is_valid()
        d = self.cleaned_data
        if d.get("q"):
            qs = qs.filter(
                Q(title__icontains=d["q"])
                | Q(area__icontains=d["q"])
                | Q(city__icontains=d["q"])
            )
        if d.get("city"):
            qs = qs.filter(city__iexact=d["city"])
        if d.get("property_type"):
            qs = qs.filter(property_type=d["property_type"])
        if d.get("listing_type"):
            qs = qs.filter(listing_type=d["listing_type"])
        if d.get("min_price") is not None:
            qs = qs.filter(price__gte=d["min_price"])
        if d.get("max_price") is not None:
            qs = qs.filter(price__lte=d["max_price"])
        if d.get("bedrooms"):
            qs = qs.filter(bedrooms__gte=int(d["bedrooms"]))
        if d.get("bathrooms"):
            qs = qs.filter(bathrooms__gte=int(d["bathrooms"]))
        if d.get("min_area") is not None:
            qs = qs.filter(area_sqft__gte=d["min_area"])

        ordering = {
            "price_asc": ["price", "-created_at"],
            "price_desc": ["-price", "-created_at"],
        }.get(d.get("sort"), ["-created_at"])
        return qs.order_by(*ordering)


class InquiryForm(forms.ModelForm):
    # Honeypot: hidden from humans with CSS; bots tend to fill it in.
    website = forms.CharField(required=False, label="Leave this field empty")
    property_id = forms.IntegerField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = Inquiry
        fields = ["name", "email", "phone", "message"]
        widgets = {
            "name": forms.TextInput(
                attrs={"placeholder": "Your full name", "autocomplete": "name"}
            ),
            "email": forms.EmailInput(
                attrs={"placeholder": "you@example.com", "autocomplete": "email"}
            ),
            "phone": forms.TextInput(
                attrs={"placeholder": "Optional", "autocomplete": "tel"}
            ),
            "message": forms.Textarea(
                attrs={"rows": 4, "placeholder": "How can we help you?"}
            ),
        }

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if len(name) < 2:
            raise forms.ValidationError("Please enter your name.")
        return name

    def clean_phone(self):
        phone = self.cleaned_data.get("phone", "").strip()
        allowed = set("0123456789+-() ")
        if phone and (not set(phone) <= allowed or sum(c.isdigit() for c in phone) < 7):
            raise forms.ValidationError("Please enter a valid phone number.")
        return phone

    def clean_message(self):
        message = self.cleaned_data["message"].strip()
        if len(message) < 10:
            raise forms.ValidationError("Please write a slightly longer message.")
        return message

    @property
    def is_spam(self):
        return bool(self.data.get("website"))
