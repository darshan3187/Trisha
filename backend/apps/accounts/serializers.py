"""Serializers for registration, authentication, and profile management."""

from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import User


class RegisterSerializer(serializers.ModelSerializer):
    """Signup serializer enforcing age gate (18+) and specific legal consents."""

    password = serializers.CharField(
        write_only=True, required=True, style={"input_type": "password"}
    )
    confirm_age_18 = serializers.BooleanField(required=True)
    accept_terms = serializers.BooleanField(required=True)
    accept_privacy = serializers.BooleanField(required=True)
    accept_disclaimer = serializers.BooleanField(required=True)
    marketing_consent = serializers.BooleanField(required=False, default=False)

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "password",
            "confirm_age_18",
            "accept_terms",
            "accept_privacy",
            "accept_disclaimer",
            "marketing_consent",
        )

    def validate_confirm_age_18(self, value: bool) -> bool:
        if not value:
            raise serializers.ValidationError(
                "You must confirm that you are at least 18 years of age."
            )
        return value

    def validate_accept_terms(self, value: bool) -> bool:
        if not value:
            raise serializers.ValidationError("You must accept the Terms of Service.")
        return value

    def validate_accept_privacy(self, value: bool) -> bool:
        if not value:
            raise serializers.ValidationError("You must accept the Privacy Policy.")
        return value

    def validate_accept_disclaimer(self, value: bool) -> bool:
        if not value:
            raise serializers.ValidationError(
                "You must read and accept the Statutory Investment Disclaimer."
            )
        return value

    def validate_password(self, value: str) -> str:
        validate_password(value)
        return value

    def create(self, validated_data: dict) -> User:
        # Pop consent fields before creating user record
        validated_data.pop("confirm_age_18")
        validated_data.pop("accept_terms")
        validated_data.pop("accept_privacy")
        validated_data.pop("accept_disclaimer")
        validated_data.pop("marketing_consent", None)

        password = validated_data.pop("password")
        user = User.objects.create_user(password=password, **validated_data)
        return user


class LoginSerializer(serializers.Serializer):
    """Login credential verification."""

    email = serializers.EmailField(required=True)
    password = serializers.CharField(
        required=True, write_only=True, style={"input_type": "password"}
    )

    def validate(self, attrs: dict) -> dict:
        email = attrs.get("email", "").lower().strip()
        password = attrs.get("password")

        user = authenticate(request=self.context.get("request"), email=email, password=password)
        if not user:
            raise serializers.ValidationError("Unable to authenticate with provided credentials.")
        if not user.is_active:
            raise serializers.ValidationError("This user account is inactive.")

        attrs["user"] = user
        return attrs


class VerifyEmailSerializer(serializers.Serializer):
    """Email verification token parameters."""

    uidb64 = serializers.CharField(required=True)
    token = serializers.CharField(required=True)


class PasswordResetRequestSerializer(serializers.Serializer):
    """Email parameter for requesting a password reset."""

    email = serializers.EmailField(required=True)


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Reset confirmation with single-use token."""

    uidb64 = serializers.CharField(required=True)
    token = serializers.CharField(required=True)
    new_password = serializers.CharField(
        required=True, write_only=True, style={"input_type": "password"}
    )

    def validate_new_password(self, value: str) -> str:
        validate_password(value)
        return value


class UserProfileSerializer(serializers.ModelSerializer):
    """User profile detail representation."""

    class Meta:
        model = User
        fields = ("id", "email", "role", "is_verified", "created_at")
        read_only_fields = ("id", "email", "role", "is_verified", "created_at")
