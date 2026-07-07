"""
In-memory job store.

Each job is identified by a UUID string and holds:
  - status: "pending" | "processing" | "done" | "error"
  - filename: original uploaded filename
  - file_bytes: raw bytes of the upload (for preview serving)
  - content_type: MIME type of the upload
  - result: MTOResponse (when status == "done")
  - error: error message string (when status == "error")

Trade-offs: simplest possible storage; resets on restart.
A production system would use Redis or a DB-backed queue (Celery, ARQ).
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Optional

from app.models.mto import MTOResponse


@dataclass
class Job:
    job_id: str
    filename: str
    content_type: str
    file_bytes: bytes
    status: str = "pending"
    result: Optional[MTOResponse] = None
    error: Optional[str] = None


# Module-level store — shared across the process lifetime
_store: dict[str, Job] = {}


def create_job(filename: str, content_type: str, file_bytes: bytes) -> Job:
    """Create a new job and add it to the store."""
    job_id = str(uuid.uuid4())
    job = Job(
        job_id=job_id,
        filename=filename,
        content_type=content_type,
        file_bytes=file_bytes,
    )
    _store[job_id] = job
    return job


def get_job(job_id: str) -> Optional[Job]:
    """Retrieve a job by its ID, or None if not found."""
    return _store.get(job_id)


def update_job_status(job_id: str, status: str) -> None:
    job = _store[job_id]
    job.status = status


def set_job_done(job_id: str, result: MTOResponse) -> None:
    job = _store[job_id]
    job.status = "done"
    job.result = result


def set_job_error(job_id: str, error: str) -> None:
    job = _store[job_id]
    job.status = "error"
    job.error = error
