import logging

from django.conf import settings
from django.contrib import messages
from django.core.cache import cache
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from .forms import InquiryForm, PropertyFilterForm
from .models import Agent, Property

logger = logging.getLogger(__name__)

PER_PAGE = 9


def _base_qs():
    return (
        Property.objects.available()
        .select_related("agent")
        .prefetch_related("images")
    )


def _cities():
    return (
        Property.objects.available()
        .order_by("city")
        .values_list("city", flat=True)
        .distinct()
    )


def home(request):
    city_counts = (
        Property.objects.available()
        .values("city")
        .annotate(count=Count("id"))
        .order_by("-count", "city")[:6]
    )
    # A cover image for each city card (the newest listing in that city).
    cities = []
    for row in city_counts:
        prop = _base_qs().filter(city=row["city"]).first()
        cities.append({**row, "image": prop.cover_image if prop else None})

    context = {
        "featured": _base_qs().filter(is_featured=True)[:6],
        "cities": cities,
        "agents": Agent.objects.all()[:4],
        "search_form": PropertyFilterForm(cities=_cities()),
        "total_listings": Property.objects.available().count(),
    }
    return render(request, "listings/home.html", context)


def property_list(request):
    form = PropertyFilterForm(request.GET or None, cities=_cities())
    qs = form.filter_queryset(_base_qs()) if form.is_bound else _base_qs()

    paginator = Paginator(qs, PER_PAGE)
    page_obj = paginator.get_page(request.GET.get("page"))

    # Query string without "page" so pagination links keep the filters.
    params = request.GET.copy()
    params.pop("page", None)
    active_filters = any(
        v for k, v in request.GET.items() if k not in ("page", "sort")
    )

    context = {
        "form": form,
        "page_obj": page_obj,
        "properties": page_obj.object_list,
        "result_count": paginator.count,
        "querystring": params.urlencode(),
        "active_filters": active_filters,
    }
    return render(request, "listings/property_list.html", context)


def property_detail(request, slug):
    prop = get_object_or_404(
        Property.objects.select_related("agent").prefetch_related("images"),
        slug=slug,
        is_available=True,
    )
    similar = (
        _base_qs()
        .filter(Q(city=prop.city) | Q(property_type=prop.property_type))
        .exclude(pk=prop.pk)
        .order_by("-is_featured", "-created_at")[:3]
    )
    form = InquiryForm(
        initial={
            "property_id": prop.pk,
            "message": f'Hi, I am interested in "{prop.title}". Please contact me with more details.',
        }
    )
    context = {"property": prop, "images": prop.images.all(), "similar": similar, "form": form}
    return render(request, "listings/property_detail.html", context)


def about(request):
    return render(
        request,
        "listings/about.html",
        {"agents": Agent.objects.all(), "total_listings": Property.objects.available().count()},
    )


def contact(request):
    return render(request, "listings/contact.html", {"form": InquiryForm()})


# ---------------------------------------------------------------------------
# Inquiry submission (AJAX + no-JS fallback)
# ---------------------------------------------------------------------------
def _client_ip(request):
    # Only trust a proxy header when explicitly configured (CLIENT_IP_HEADER):
    # otherwise X-Forwarded-For style headers could be spoofed.
    header = settings.CLIENT_IP_HEADER
    if header and request.META.get(header):
        return request.META[header].split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def _rate_limited(request):
    key = f"inquiry-rl:{_client_ip(request)}"
    window = settings.INQUIRY_RATE_WINDOW
    if cache.add(key, 1, timeout=window):
        return False
    try:
        count = cache.incr(key)
    except ValueError:
        cache.set(key, 1, timeout=window)
        return False
    return count > settings.INQUIRY_RATE_LIMIT


def _wants_json(request):
    return (
        request.headers.get("x-requested-with") == "XMLHttpRequest"
        or "application/json" in request.headers.get("accept", "")
    )


def _respond(request, ok, message, errors=None, status=200, next_url=None):
    if _wants_json(request):
        return JsonResponse(
            {"ok": ok, "message": message, "errors": errors or {}}, status=status
        )
    (messages.success if ok else messages.error)(request, message)
    return redirect(next_url or reverse("listings:contact"))


@require_POST
def submit_inquiry(request):
    form = InquiryForm(request.POST)
    prop = None
    prop_id = request.POST.get("property_id")
    if prop_id and prop_id.isdigit():
        prop = Property.objects.filter(pk=int(prop_id)).first()
    next_url = prop.get_absolute_url() if prop else None
    success_msg = "Thank you! Your message has been sent. An agent will contact you shortly."

    # Honeypot: pretend success so bots learn nothing, but save nothing.
    if form.is_spam:
        return _respond(request, True, success_msg, next_url=next_url)

    if _rate_limited(request):
        return _respond(
            request,
            False,
            "Too many messages sent. Please try again later.",
            status=429,
            next_url=next_url,
        )

    if not form.is_valid():
        errors = {field: [str(e) for e in errs] for field, errs in form.errors.items()}
        return _respond(
            request,
            False,
            "Please correct the highlighted fields.",
            errors=errors,
            status=400,
            next_url=next_url,
        )

    inquiry = form.save(commit=False)
    inquiry.property = prop
    inquiry.save()

    if settings.INQUIRY_NOTIFY_EMAIL:
        try:
            send_mail(
                subject=f"New inquiry: {prop.title if prop else 'General contact'}",
                message=f"From: {inquiry.name} <{inquiry.email}>\n"
                f"Phone: {inquiry.phone or '-'}\n\n{inquiry.message}",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[settings.INQUIRY_NOTIFY_EMAIL],
                fail_silently=False,
            )
        except Exception:  # email problems must never break the form
            logger.exception("Could not send inquiry notification email")

    return _respond(request, True, success_msg, next_url=next_url)


# ---------------------------------------------------------------------------
# SEO helpers & error pages
# ---------------------------------------------------------------------------
@require_GET
def robots_txt(request):
    lines = [
        "User-agent: *",
        "Disallow: /admin/",
        "Allow: /",
        "",
        f"Sitemap: {request.build_absolute_uri(reverse('sitemap'))}",
    ]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain")
