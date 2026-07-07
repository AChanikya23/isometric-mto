"""
Tests for API endpoints using FastAPI TestClient.
These tests use the mock pipeline (no API key required).
"""
from __future__ import annotations

import io
import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _make_png_bytes() -> bytes:
    """Create a minimal 1x1 white PNG in memory (no external files required)."""
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (10, 10), color=(255, 255, 255)).save(buf, format="PNG")
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

def test_health_check():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "api_key_configured" in data


# ---------------------------------------------------------------------------
# Upload endpoint — happy path
# ---------------------------------------------------------------------------

def test_upload_png_returns_job_id():
    png_bytes = _make_png_bytes()
    response = client.post(
        "/api/upload",
        files={"file": ("test_iso.png", io.BytesIO(png_bytes), "image/png")},
    )
    assert response.status_code == 200
    data = response.json()
    assert "job_id" in data
    assert data["status"] == "pending"
    assert data["filename"] == "test_iso.png"


# ---------------------------------------------------------------------------
# Upload endpoint — validation errors
# ---------------------------------------------------------------------------

def test_upload_rejects_wrong_content_type():
    response = client.post(
        "/api/upload",
        files={"file": ("malware.exe", io.BytesIO(b"MZ"), "application/octet-stream")},
    )
    assert response.status_code == 415


def test_upload_rejects_empty_file():
    response = client.post(
        "/api/upload",
        files={"file": ("empty.png", io.BytesIO(b""), "image/png")},
    )
    assert response.status_code == 400


# ---------------------------------------------------------------------------
# MTO result endpoint
# ---------------------------------------------------------------------------

def test_get_mto_not_found():
    response = client.get("/api/mto/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


def test_full_pipeline_with_mock(monkeypatch):
    """
    End-to-end test: upload a drawing, wait for background processing to complete,
    then retrieve the MTO. Uses the mock extractor (no API key needed).
    """
    import time

    # Ensure we use mock (no real API key in test env)
    monkeypatch.setattr("app.config.settings.gemini_api_key", "")

    png_bytes = _make_png_bytes()
    upload_resp = client.post(
        "/api/upload",
        files={"file": ("iso_test.png", io.BytesIO(png_bytes), "image/png")},
    )
    assert upload_resp.status_code == 200
    job_id = upload_resp.json()["job_id"]

    # Poll until done (background task runs in the same thread with TestClient)
    for _ in range(20):
        mto_resp = client.get(f"/api/mto/{job_id}")
        assert mto_resp.status_code == 200
        if mto_resp.json()["status"] in ("done", "error"):
            break
        time.sleep(0.5)

    data = mto_resp.json()
    assert data["status"] == "done", f"Expected done, got: {data}"
    assert len(data["items"]) > 0
    assert data["summary"]["total_pipe_length_m"] > 0
    assert data["drawing_meta"]["is_mock"] is True


# ---------------------------------------------------------------------------
# CSV export endpoint
# ---------------------------------------------------------------------------

def test_csv_export(monkeypatch):
    """Upload, wait for processing, then download CSV."""
    import time

    monkeypatch.setattr("app.config.settings.gemini_api_key", "")

    png_bytes = _make_png_bytes()
    upload_resp = client.post(
        "/api/upload",
        files={"file": ("iso_csv_test.png", io.BytesIO(png_bytes), "image/png")},
    )
    job_id = upload_resp.json()["job_id"]

    for _ in range(20):
        mto_resp = client.get(f"/api/mto/{job_id}")
        if mto_resp.json()["status"] in ("done", "error"):
            break
        time.sleep(0.5)

    csv_resp = client.get(f"/api/mto/{job_id}/csv")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    content = csv_resp.text
    assert "Item No." in content
    assert "PIPE" in content
