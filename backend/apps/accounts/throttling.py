"""Custom DRF throttle classes for login brute-force and abuse protection."""

from rest_framework.throttling import SimpleRateThrottle


class LoginRateThrottle(SimpleRateThrottle):
    """Stricter throttling for authentication endpoints to prevent credential stuffing."""

    scope = "login"

    def get_cache_key(self, request, view):
        if request.user.is_authenticated:
            return f"throttle_login_user_{request.user.pk}"
        return f"throttle_login_ip_{self.get_ident(request)}"


class UploadRateThrottle(SimpleRateThrottle):
    """Per-user upload rate throttling."""

    scope = "upload"

    def get_cache_key(self, request, view):
        if request.user.is_authenticated:
            return f"throttle_upload_user_{request.user.pk}"
        return f"throttle_upload_ip_{self.get_ident(request)}"
