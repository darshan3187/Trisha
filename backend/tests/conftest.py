"""Pytest fixtures for backend API and integration tests."""

import io

import fitz  # PyMuPDF
import pytest
from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

User = get_user_model()


@pytest.fixture
def api_client():
    """Unauthenticated DRF test client."""
    return APIClient()


@pytest.fixture
def user_a(db):
    """Primary verified user A."""
    user = User.objects.create_user(
        email="user_a@example.com",
        password="ValidPassword123!",
        is_verified=True,
    )
    return user


@pytest.fixture
def user_b(db):
    """Secondary verified user B for IDOR testing."""
    user = User.objects.create_user(
        email="user_b@example.com",
        password="ValidPassword456!",
        is_verified=True,
    )
    return user


@pytest.fixture
def admin_user(db):
    """Admin user."""
    user = User.objects.create_superuser(
        email="admin@example.com",
        password="AdminPassword123!",
    )
    return user


@pytest.fixture
def auth_client_a(api_client, user_a):
    """Client authenticated as user A via Token."""
    token, _ = Token.objects.get_or_create(user=user_a)
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
    client.user = user_a
    return client


@pytest.fixture
def auth_client_b(api_client, user_b):
    """Client authenticated as user B via Token."""
    token, _ = Token.objects.get_or_create(user=user_b)
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
    client.user = user_b
    return client


@pytest.fixture
def make_sample_pdf():
    """Helper to create a real minimal in-memory PDF with specified page count."""

    def _create(pages: int = 1, text: str = "Sample IPO Prospectus Content"):
        doc = fitz.open()
        for i in range(pages):
            page = doc.new_page(width=595, height=842)
            page.insert_text((50, 72), f"{text} - Page {i + 1}")
        buf = io.BytesIO()
        doc.save(buf)
        doc.close()
        buf.seek(0)
        return buf

    return _create
