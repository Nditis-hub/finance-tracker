from .models import User


def pending_access_requests(request):
    """Number of people waiting for an admin to approve their account (shown to admins only)."""
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated and user.is_hotel_admin:
        return {"pending_user_count": User.objects.filter(is_active=False, last_login__isnull=True).count()}
    return {}