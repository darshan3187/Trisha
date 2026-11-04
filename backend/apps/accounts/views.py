"""Views for user registration, authentication, verification, and lifecycle management."""

import logging

from django.conf import settings
from django.contrib.auth import login, logout
from django.core.mail import send_mail
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status
from rest_framework.authtoken.models import Token
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.compliance.models import ConsentDocumentType, ConsentRecord
from apps.compliance.utils import hash_ip_address

from .models import User
from .serializers import (
    LoginSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    UserProfileSerializer,
    VerifyEmailSerializer,
)
from .throttling import LoginRateThrottle
from .tokens import email_verification_token, password_reset_token

logger = logging.getLogger(__name__)


@extend_schema(request=RegisterSerializer, responses={201: UserProfileSerializer})
class RegisterView(APIView):
    """User signup requiring age confirmation and distinct legal consents."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        # Hash IP address per DPDP data minimisation principle
        client_ip = request.META.get("REMOTE_ADDR", "")
        ip_hash = hash_ip_address(client_ip)

        user = serializer.save()

        # Record consent records with current versions
        consents = [
            (ConsentDocumentType.TERMS, "1.0.0"),
            (ConsentDocumentType.PRIVACY, "1.0.0"),
            (ConsentDocumentType.DISCLAIMER, "1.0.0"),
        ]
        if serializer.validated_data.get("marketing_consent"):
            consents.append((ConsentDocumentType.MARKETING, "1.0.0"))

        for doc_type, ver in consents:
            ConsentRecord.objects.create(
                user=user,
                document_type=doc_type,
                version=ver,
                ip_hash=ip_hash,
            )

        # Generate email verification token and send email
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = email_verification_token.make_token(user)
        verification_link = f"/verify-email?uid={uid}&token={token}"

        send_mail(
            subject="Verify your IPO Analyzer account",
            message=f"Welcome! Please verify your email using this link: {verification_link}",
            from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@ipoanalyzer.internal"),
            recipient_list=[user.email],
            fail_silently=True,
        )

        auth_token, _ = Token.objects.get_or_create(user=user)
        login(request, user)
        return Response(
            {
                "message": "User registered successfully. A verification link has been sent to your email.",
                "user": UserProfileSerializer(user).data,
                "token": auth_token.key,
            },
            status=status.HTTP_201_CREATED,
        )


@extend_schema(request=VerifyEmailSerializer, responses={200: dict})
class VerifyEmailView(APIView):
    """Verify email address using time-limited token."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        uidb64 = serializer.validated_data["uidb64"]
        token = serializer.validated_data["token"]

        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = User.objects.get(pk=uid)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            return Response(
                {"detail": "Invalid or expired verification link."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not email_verification_token.check_token(user, token):
            return Response(
                {"detail": "Invalid or expired verification link."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.is_verified = True
        user.save(update_fields=["is_verified"])
        return Response(
            {"message": "Email verified successfully."},
            status=status.HTTP_200_OK,
        )


@extend_schema(request=LoginSerializer, responses={200: dict})
class LoginView(APIView):
    """Email and password login with brute-force rate limiting."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [LoginRateThrottle]

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user = serializer.validated_data["user"]
        login(request, user)
        token, _ = Token.objects.get_or_create(user=user)

        return Response(
            {
                "token": token.key,
                "user": UserProfileSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )


@extend_schema(request=None, responses={200: dict})
class LogoutView(APIView):
    """Invalidate session and authentication token."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        logout(request)
        return Response({"message": "Successfully logged out."}, status=status.HTTP_200_OK)


@extend_schema(request=PasswordResetRequestSerializer, responses={200: dict})
class PasswordResetRequestView(APIView):
    """Initiate password reset flow without user enumeration."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [LoginRateThrottle]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data["email"].lower().strip()
        user = User.objects.filter(email=email).first()

        if user and user.is_active:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = password_reset_token.make_token(user)
            reset_link = f"/reset-password?uid={uid}&token={token}"

            send_mail(
                subject="Password Reset Request - IPO Analyzer",
                message=f"You requested a password reset. Use this link: {reset_link}",
                from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@ipoanalyzer.internal"),
                recipient_list=[user.email],
                fail_silently=True,
            )

        # Always return the exact same generic response to prevent email enumeration
        return Response(
            {
                "message": (
                    "If an account exists with this email address, a password reset link has been sent."
                )
            },
            status=status.HTTP_200_OK,
        )


@extend_schema(request=PasswordResetConfirmSerializer, responses={200: dict})
class PasswordResetConfirmView(APIView):
    """Set new password using single-use token."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        uidb64 = serializer.validated_data["uidb64"]
        token = serializer.validated_data["token"]
        new_password = serializer.validated_data["new_password"]

        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = User.objects.get(pk=uid)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            return Response(
                {"detail": "Invalid or expired reset token."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not password_reset_token.check_token(user, token):
            return Response(
                {"detail": "Invalid or expired reset token."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(new_password)
        user.save()
        # Invalidate existing auth tokens on password change
        Token.objects.filter(user=user).delete()

        return Response(
            {"message": "Password reset successfully. You may now log in with your new password."},
            status=status.HTTP_200_OK,
        )


@extend_schema(responses={200: UserProfileSerializer})
class MeView(APIView):
    """Retrieve profile details for currently authenticated user."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(UserProfileSerializer(request.user).data)


@extend_schema(request=None, responses={200: dict})
class DeleteAccountView(APIView):
    """Completely delete user account and associated personal data per DPDP Act rights."""

    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request):
        user = request.user
        user_id = str(user.pk)
        logger.info(f"User {user_id} requested complete account deletion.")

        # Delete user record (cascading deletes associated personal records and consent logs)
        user.delete()
        return Response(
            {"message": "Account and associated personal records have been completely deleted."},
            status=status.HTTP_200_OK,
        )
