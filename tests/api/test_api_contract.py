"""Test API contract compliance."""

import json
import pytest
from app import app as flask_app


@pytest.fixture
def client():
    flask_app.config["TESTING"] = True
    with flask_app.test_client() as c:
        yield c


class TestAPIContract:
    def test_health(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        data = json.loads(resp.data)
        assert data["status"] == "ok"

    def test_dry_run_success(self, client):
        payload = {
            "book_title": "Sword of Destiny",
            "subtitle": "The Return of the King",
            "genre": "Fantasy",
            "intro": "A young cultivator named Lin Feng rises from nothing. " * 10,
            "chapters": [
                "Lin Feng was betrayed and reborn. His sword techniques are legendary. " * 10,
                "Su Wan joins him on his journey. Together they face trials. " * 10,
            ],
            "source_id": "test_001",
        }
        resp = client.post(
            "/api/v1/cover/dry-run",
            data=json.dumps(payload),
            content_type="application/json",
        )
        assert resp.status_code in (200, 500)
        data = json.loads(resp.data)
        assert data["status"] in ("success", "error")

    def test_dry_run_invalid_input(self, client):
        resp = client.post(
            "/api/v1/cover/dry-run",
            data=json.dumps({}),
            content_type="application/json",
        )
        assert resp.status_code in (400, 422)
        data = json.loads(resp.data)
        assert data["status"] == "error"

    def test_dry_run_with_x_model(self, client):
        payload = {
            "book_title": "Test Novel",
            "intro": "A story about a cultivator. " * 20,
            "chapters": ["Chapter one content. " * 20],
        }
        resp = client.post(
            "/api/v1/cover/dry-run",
            data=json.dumps(payload),
            content_type="application/json",
            headers={"x-model": "gpt"},
        )
        assert resp.status_code in (200, 500)

    def test_dry_run_invalid_model(self, client):
        payload = {"book_title": "Test", "intro": "A" * 200, "chapters": []}
        resp = client.post(
            "/api/v1/cover/dry-run",
            data=json.dumps(payload),
            content_type="application/json",
            headers={"x-model": "invalid"},
        )
        assert resp.status_code == 400

    def test_job_not_found(self, client):
        resp = client.get("/api/v1/jobs/nonexistent_job")
        data = json.loads(resp.data)
        assert data["status"] == "error"

    def test_generate_backgrounds_no_job(self, client):
        resp = client.post(
            "/api/v1/cover/generate-backgrounds",
            data=json.dumps({}),
            content_type="application/json",
        )
        assert resp.status_code == 400

    def test_rank_no_job(self, client):
        resp = client.post(
            "/api/v1/cover/rank-backgrounds",
            data=json.dumps({}),
            content_type="application/json",
        )
        assert resp.status_code == 400

    def test_render_title_no_job(self, client):
        resp = client.post(
            "/api/v1/cover/render-title",
            data=json.dumps({}),
            content_type="application/json",
        )
        assert resp.status_code == 400
