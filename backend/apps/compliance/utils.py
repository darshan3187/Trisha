"""Compliance helper utilities."""

import hashlib

from django.conf import settings


def hash_ip_address(ip: str) -> str:
    """Compute a deterministic, salted SHA-256 hash of an IP address.

    Under Section 3 of India's DPDP Act, 2023, IP addresses constitute personal data.
    Hashing the IP with the application's secret salt ensures we can audit uniqueness
    and defend against fraudulent registrations without storing raw personal identifiers.
    """
    if not ip:
        return ""
    salt = getattr(settings, "SECRET_KEY", "default_salt")[:16]
    return hashlib.sha256(f"{salt}:{ip}".encode()).hexdigest()
