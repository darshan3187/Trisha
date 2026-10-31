"""Shared object-level ownership and role permission classes."""

from typing import Any

from rest_framework import permissions
from rest_framework.request import Request
from rest_framework.views import APIView


class IsOwner(permissions.BasePermission):
    """Strict ownership verification: user must match obj.owner or obj.user."""

    def has_object_permission(self, request: Request, view: APIView, obj: Any) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False

        # Admin cannot read private user uploads/data through the standard API
        target_user = getattr(
            obj,
            "owner",
            getattr(obj, "user", getattr(getattr(obj, "document", None), "owner", None)),
        )
        return target_user == request.user


class IsOwnerOrPublic(permissions.BasePermission):
    """Allows read access if visibility is public; write access only to owner."""

    def has_object_permission(self, request: Request, view: APIView, obj: Any) -> bool:
        # Check public visibility on document or associated document
        doc = getattr(obj, "document", obj)
        visibility = getattr(doc, "visibility", None)

        if request.method in permissions.SAFE_METHODS and visibility == "public":
            return True

        if not request.user or not request.user.is_authenticated:
            return False

        target_user = getattr(
            obj,
            "owner",
            getattr(obj, "user", getattr(getattr(obj, "document", None), "owner", None)),
        )
        return target_user == request.user


class IsAdminUserRole(permissions.BasePermission):
    """Requires role='admin' or is_staff=True."""

    def has_permission(self, request: Request, view: APIView) -> bool:
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.role == "admin" or request.user.is_staff)
        )
