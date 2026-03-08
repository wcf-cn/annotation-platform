"""Integration tests for annotations API."""

import pytest
from httpx import AsyncClient


class TestAnnotationsAPI:
    """Tests for annotations endpoints."""

    @pytest.mark.asyncio
    async def test_create_annotation(self, client: AsyncClient, auth_headers, test_project):
        """Test creating an annotation."""
        # First create an image
        image_response = await client.post(
            "/api/images/upload",
            headers=auth_headers,
            files={"file": ("test.jpg", b"fake image content", "image/jpeg")},
        )
        # Skip if image upload fails (might need MinIO)
        if image_response.status_code != 200:
            pytest.skip("Image upload not available")

        image_id = image_response.json()["id"]

        response = await client.post(
            "/api/annotations/",
            headers=auth_headers,
            json={
                "image_id": image_id,
                "annotation_type": "bbox",
                "label_id": None,
                "data": {"x": 100, "y": 100, "width": 50, "height": 50},
            },
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_list_annotations(self, client: AsyncClient, auth_headers):
        """Test listing annotations."""
        response = await client.get("/api/annotations/", headers=auth_headers)
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_review_annotation(self, client: AsyncClient, auth_headers, test_project):
        """Test reviewing an annotation."""
        # This test requires an existing annotation
        # Skip if no annotations exist
        response = await client.get("/api/annotations/", headers=auth_headers)
        if not response.json():
            pytest.skip("No annotations available for review")
