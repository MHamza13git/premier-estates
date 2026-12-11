from django import template
from django.contrib.humanize.templatetags.humanize import intcomma

register = template.Library()


@register.filter
def money(value):
    """Format a price as $1,250,000 (no decimals)."""
    try:
        return f"${intcomma(int(round(float(value))))}"
    except (TypeError, ValueError):
        return value


@register.simple_tag(takes_context=True)
def page_url(context, page_number):
    """Build a pagination URL that keeps the current filters."""
    qs = context.get("querystring", "")
    return f"?{qs + '&' if qs else ''}page={page_number}"
