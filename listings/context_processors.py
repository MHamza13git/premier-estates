from django.db.utils import OperationalError, ProgrammingError

from .models import SiteSettings


def site_settings(request):
    """Make the single SiteSettings row available in every template."""
    try:
        settings_obj = SiteSettings.load()
    except (OperationalError, ProgrammingError):  # before migrations run
        settings_obj = SiteSettings()
    return {"site": settings_obj}
