"""Authentication, registration, rate limiting, and password reset tests."""

import pytest
from apps.accounts.tokens import email_verification_token, password_reset_token
from django.contrib.auth import get_user_model
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

User = get_user_model()


@pytest.mark.django_db
class TestRegistration:
    """Test user onboarding and compliance gates."""

    def test_registration_success(self, api_client):
        payload = {
            "email": "newuser@example.com",
            "password": "StrongPassword123!",
            "confirm_age_18": True,
            "accept_terms": True,
            "accept_privacy": True,
            "accept_disclaimer": True,
        }
        res = api_client.post("/api/v1/auth/register/", payload, format="json")
        assert res.status_code == 201
        assert "message" in res.data
        user = User.objects.get(email="newuser@example.com")
        assert not user.is_verified
        # Verify consent records were created
        assert user.consent_records.count() == 3

    def test_registration_under_18_rejected(self, api_client):
        payload = {
            "email": "minor@example.com",
            "password": "StrongPassword123!",
            "confirm_age_18": False,
            "accept_terms": True,
            "accept_privacy": True,
            "accept_disclaimer": True,
        }
        res = api_client.post("/api/v1/auth/register/", payload, format="json")
        assert res.status_code == 400
        assert "confirm_age_18" in res.data

    def test_registration_missing_consent_rejected(self, api_client):
        payload = {
            "email": "noconsent@example.com",
            "password": "StrongPassword123!",
            "confirm_age_18": True,
            "accept_terms": True,
            "accept_privacy": False,  # Missing privacy consent
            "accept_disclaimer": True,
        }
        res = api_client.post("/api/v1/auth/register/", payload, format="json")
        assert res.status_code == 400
        assert "accept_privacy" in res.data


@pytest.mark.django_db
class TestLoginAndSession:
    """Test login authentication and token issuance."""

    def test_login_success(self, api_client, user_a):
        payload = {
            "email": "user_a@example.com",
            "password": "ValidPassword123!",
        }
        res = api_client.post("/api/v1/auth/login/", payload, format="json")
        assert res.status_code == 200
        assert "token" in res.data
        assert res.data["user"]["email"] == "user_a@example.com"

    def test_login_invalid_password(self, api_client, user_a):
        payload = {
            "email": "user_a@example.com",
            "password": "WrongPassword999!",
        }
        res = api_client.post("/api/v1/auth/login/", payload, format="json")
        assert res.status_code == 400
        assert "non_field_errors" in res.data or "error" in res.data

    def test_logout(self, auth_client_a):
        res = auth_client_a.post("/api/v1/auth/logout/")
        assert res.status_code == 200
        # Subsequent requests with old credentials should fail
        me_res = auth_client_a.get("/api/v1/auth/me/")
        assert me_res.status_code == 401


@pytest.mark.django_db
class TestEmailVerificationAndReset:
    """Test token-based email verification and password reset without account enumeration."""

    def test_verify_email(self, api_client, db):
        unverified = User.objects.create_user(
            email="unverified@example.com",
            password="Password123!",
            is_verified=False,
        )
        uidb64 = urlsafe_base64_encode(force_bytes(unverified.pk))
        token = email_verification_token.make_token(unverified)

        payload = {"uidb64": uidb64, "token": token}
        res = api_client.post("/api/v1/auth/verify-email/", payload, format="json")
        assert res.status_code == 200
        unverified.refresh_from_db()
        assert unverified.is_verified is True

    def test_password_reset_request_no_enumeration(self, api_client, user_a):
        # Existing email
        res1 = api_client.post(
            "/api/v1/auth/password-reset/",
            {"email": "user_a@example.com"},
            format="json",
        )
        assert res1.status_code == 200

        # Non-existing email
        res2 = api_client.post(
            "/api/v1/auth/password-reset/",
            {"email": "nonexistent_email_12345@example.com"},
            format="json",
        )
        assert res2.status_code == 200
        # Message must be identical to prevent user enumeration
        assert res1.data["message"] == res2.data["message"]

    def test_password_reset_confirm(self, api_client, user_a):
        uidb64 = urlsafe_base64_encode(force_bytes(user_a.pk))
        token = password_reset_token.make_token(user_a)

        payload = {
            "uidb64": uidb64,
            "token": token,
            "new_password": "BrandNewPassword999!",
        }
        res = api_client.post("/api/v1/auth/password-reset/confirm/", payload, format="json")
        assert res.status_code == 200

        # Login with new password
        login_res = api_client.post(
            "/api/v1/auth/login/",
            {"email": "user_a@example.com", "password": "BrandNewPassword999!"},
            format="json",
        )
        assert login_res.status_code == 200


@pytest.mark.django_db
class TestUserProfile:
    """Test authenticated profile endpoints."""

    def test_get_me(self, auth_client_a, user_a):
        res = auth_client_a.get("/api/v1/auth/me/")
        assert res.status_code == 200
        assert res.data["email"] == user_a.email

    def test_unauthenticated_me_denied(self, api_client):
        res = api_client.get("/api/v1/auth/me/")
        assert res.status_code == 401
