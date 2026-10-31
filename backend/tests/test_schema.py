"""OpenAPI schema generation and documentation completeness tests."""

import pytest
from drf_spectacular.generators import SchemaGenerator


@pytest.mark.django_db
class TestOpenAPISchema:
    """Ensure OpenAPI schema generates valid specification without unhandled errors."""

    def test_schema_generation_succeeds(self):
        generator = SchemaGenerator()
        schema = generator.get_schema(request=None, public=True)

        assert schema is not None
        assert "paths" in schema
        paths = schema["paths"]

        # Assert key versioned endpoints exist in generated schema
        assert "/api/v1/auth/register/" in paths
        assert "/api/v1/auth/login/" in paths
        assert "/api/v1/documents/upload/" in paths
        assert "/api/v1/analysis/{document_id}/start/" in paths
        assert "/api/v1/reports/{id}/" in paths
        assert "/api/v1/reports/{id}/citations/" in paths
        assert "/api/v1/compare/" in paths
        assert "/api/v1/planner/" in paths
        assert "/api/v1/consent/documents/" in paths
        assert "/api/v1/data-rights/export/" in paths

    def test_schema_endpoint_accessible(self, api_client):
        res = api_client.get("/api/v1/schema/")
        assert res.status_code == 200
        assert "openapi" in res.data or "paths" in res.data
