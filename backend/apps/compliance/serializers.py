"""Serializers for statutory consent tracking."""

from rest_framework import serializers

from .models import ConsentDocumentType, ConsentRecord


class ConsentRecordSerializer(serializers.ModelSerializer):
    """Read-only representation of a user's consent record."""

    class Meta:
        model = ConsentRecord
        fields = (
            "id",
            "document_type",
            "version",
            "accepted_at",
            "withdrawn_at",
        )
        read_only_fields = fields


class AcceptConsentSerializer(serializers.Serializer):
    """Parameters for explicitly recording consent to an updated document version."""

    document_type = serializers.ChoiceField(choices=ConsentDocumentType.choices)
    version = serializers.CharField(max_length=20)


class RequiredDocumentItemSerializer(serializers.Serializer):
    """Metadata and draft text for a statutory or policy document."""

    document_type = serializers.CharField()
    title = serializers.CharField()
    version = serializers.CharField()
    is_required = serializers.BooleanField()
    content = serializers.CharField()
