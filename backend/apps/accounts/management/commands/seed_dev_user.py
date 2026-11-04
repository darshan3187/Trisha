"""Management command to seed a default development and testing user."""

from django.core.management.base import BaseCommand
from rest_framework.authtoken.models import Token

from apps.accounts.models import User
from apps.compliance.models import ConsentDocumentType, ConsentRecord


class Command(BaseCommand):
    help = "Seeds a standard development user (user_a@example.com / ValidPassword123!)"

    def handle(self, *args, **options):
        email = "user_a@example.com"
        password = "ValidPassword123!"

        user, created = User.objects.get_or_create(
            email=email,
            defaults={"is_verified": True},
        )
        user.set_password(password)
        user.is_verified = True
        user.save()

        token, _ = Token.objects.get_or_create(user=user)

        # Ensure statutory consents exist
        for doc_type in [
            ConsentDocumentType.TERMS,
            ConsentDocumentType.PRIVACY,
            ConsentDocumentType.DISCLAIMER,
        ]:
            ConsentRecord.objects.get_or_create(
                user=user,
                document_type=doc_type,
                version="1.0.0",
                defaults={
                    "ip_hash": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
                },
            )

        status = "Created" if created else "Updated"
        self.stdout.write(self.style.SUCCESS(f"{status} dev user {email} (Token: {token.key})"))
