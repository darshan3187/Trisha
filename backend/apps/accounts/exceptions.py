"""Generic API exception handler preventing information leakage."""

import logging
from typing import Any

from django.core.exceptions import PermissionDenied
from django.http import Http404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def generic_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """Sanitize all uncaught errors so no internal stack traces or SQL leaks to clients."""
    # Let DRF handle standard HTTP/API exceptions first
    response = exception_handler(exc, context)

    if response is not None:
        return response

    view = context.get("view")
    view_name = view.__class__.__name__ if view else "UnknownView"
    logger.exception(f"Unhandled server error in {view_name}: {exc}")

    if isinstance(exc, Http404):
        return Response(
            {"detail": "The requested resource was not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    if isinstance(exc, PermissionDenied):
        return Response(
            {"detail": "You do not have permission to perform this action."},
            status=status.HTTP_403_FORBIDDEN,
        )

    # Generic server error response without internal technical details
    return Response(
        {
            "detail": "An unexpected error occurred while processing your request. Please try again later."
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
