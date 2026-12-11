from django.contrib import admin
from django.utils.html import format_html

from .models import Agent, Inquiry, Property, PropertyImage, SiteSettings


def thumb(image_field, size=60):
    if image_field:
        return format_html(
            '<img src="{}" style="width:{}px;height:{}px;object-fit:cover;border-radius:6px">',
            image_field.url,
            size,
            size,
        )
    return "-"


class PropertyImageInline(admin.TabularInline):
    model = PropertyImage
    extra = 1
    fields = ("preview", "image", "is_cover", "order")
    readonly_fields = ("preview",)

    @admin.display(description="Preview")
    def preview(self, obj):
        return thumb(obj.image) if obj.pk else "-"


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "city",
        "property_type",
        "listing_type",
        "price",
        "bedrooms",
        "agent",
        "is_featured",
        "is_available",
        "created_at",
    )
    list_editable = ("is_featured", "is_available")
    list_filter = (
        "listing_type",
        "property_type",
        "city",
        "is_featured",
        "is_available",
        "agent",
    )
    search_fields = ("title", "description", "city", "area", "address")
    prepopulated_fields = {"slug": ("title",)}
    list_select_related = ("agent",)
    date_hierarchy = "created_at"
    inlines = [PropertyImageInline]
    fieldsets = (
        (None, {"fields": ("title", "slug", "description", "agent")}),
        ("Pricing & type", {"fields": ("price", "listing_type", "property_type")}),
        ("Location", {"fields": ("city", "area", "address")}),
        (
            "Details",
            {"fields": ("bedrooms", "bathrooms", "area_sqft", "year_built")},
        ),
        ("Visibility", {"fields": ("is_featured", "is_available")}),
    )


@admin.register(PropertyImage)
class PropertyImageAdmin(admin.ModelAdmin):
    list_display = ("preview", "property", "is_cover", "order")
    list_filter = ("is_cover",)
    search_fields = ("property__title",)
    list_select_related = ("property",)

    @admin.display(description="Preview")
    def preview(self, obj):
        return thumb(obj.image, 50)


@admin.register(Agent)
class AgentAdmin(admin.ModelAdmin):
    list_display = ("preview", "name", "phone", "email", "listing_count")
    list_display_links = ("preview", "name")
    search_fields = ("name", "email", "phone")

    @admin.display(description="Photo")
    def preview(self, obj):
        return thumb(obj.photo, 40)

    @admin.display(description="Listings")
    def listing_count(self, obj):
        return obj.properties.count()


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "phone", "property", "created_at", "is_read")
    list_filter = ("is_read", "created_at")
    search_fields = ("name", "email", "phone", "message", "property__title")
    readonly_fields = ("property", "name", "email", "phone", "message", "created_at")
    list_select_related = ("property",)
    actions = ["mark_as_read", "mark_as_unread"]

    @admin.action(description="Mark selected inquiries as read")
    def mark_as_read(self, request, queryset):
        updated = queryset.update(is_read=True)
        self.message_user(request, f"{updated} inquiry(ies) marked as read.")

    @admin.action(description="Mark selected inquiries as unread")
    def mark_as_unread(self, request, queryset):
        updated = queryset.update(is_read=False)
        self.message_user(request, f"{updated} inquiry(ies) marked as unread.")


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    list_display = ("site_name", "contact_email", "contact_phone", "whatsapp_number")

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
