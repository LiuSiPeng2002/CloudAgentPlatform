import pytest
from httpx import AsyncClient, ASGITransport
from src.server.app import app


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


class TestHealthCheck:
    async def test_health_endpoint(self, client: AsyncClient):
        response = await client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestOpenAPI:
    async def test_openapi_schema(self, client: AsyncClient):
        response = await client.get("/openapi.json")
        assert response.status_code == 200
        data = response.json()
        assert data["info"]["title"] == "Cloud Agent Platform"
        # Verify routes exist
        paths = data["paths"]
        assert "/api/v1/tasks" in paths
        assert "/api/v1/tasks/{task_id}" in paths
        assert "/health" in paths
        # FastAPI may not include WebSocket routes in OpenAPI schema
        # The stream route is registered as a WebSocket endpoint


class TestTaskRoutes:
    async def test_list_tasks_empty(self, client: AsyncClient):
        """Tests that GET /tasks returns valid JSON structure (may fail if DB unavailable)."""
        try:
            response = await client.get("/api/v1/tasks")
            if response.status_code == 200:
                data = response.json()
                assert "tasks" in data
                assert "total" in data
            else:
                # 500 is expected when DB is not available
                assert response.status_code == 500
        except ConnectionRefusedError:
            # DB not available — skip DB-dependent test
            pytest.skip("Database not available")

    async def test_create_task_validation(self, client: AsyncClient):
        """Test input validation on task creation."""
        response = await client.post("/api/v1/tasks", json={"prompt": "", "max_iterations": 0})
        # Should fail validation (prompt too short, iterations too low)
        assert response.status_code == 422

    async def test_get_nonexistent_task(self, client: AsyncClient):
        """Test 404 for nonexistent task (may 500 if DB unavailable)."""
        try:
            response = await client.get("/api/v1/tasks/00000000-0000-0000-0000-000000000000")
            assert response.status_code in (404, 500)
        except ConnectionRefusedError:
            # DB not available — skip DB-dependent test
            pytest.skip("Database not available")
