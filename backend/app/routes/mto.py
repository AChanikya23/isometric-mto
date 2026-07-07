"""
MTO API routes.

Design choice: synchronous processing with BackgroundTasks.
  • POST /api/upload     — accepts multipart file; validates; queues pipeline; returns job_id immediately
  • GET  /api/mto/{job_id}       — poll for status + full MTO when done
  • GET  /api/mto/{job_id}/file  — serve the original uploaded file (for drawing preview)
  • GET  /api/mto/{job_id}/csv   — stream MTO as CSV download
  • GET  /api/health             — liveness probe

Trade-off: synchronous + BackgroundTasks means the processing happens after
the HTTP response is sent, so the client polls GET /api/mto/{job_id}.
This avoids request timeout issues for slow LLM calls (typical 15-60 seconds).
"""
from __future__ import annotations

import csv
import io
import logging
from typing import Any

from fastapi import APIRouter, BackgroundTasks, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse, Response

from app.config import settings
from app.models.mto import JobStatus, MTOResponse, UploadResponse
from app.services import job_store, pipeline

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api")

# Allowed MIME types
ALLOWED_TYPES: set[str] = {
    "image/png",
    "image/jpeg",
    "image/jpg",
    "image/webp",
    "application/pdf",
}


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@router.get("/health", tags=["health"])
async def health_check() -> dict[str, Any]:
    """Liveness probe — always returns 200 OK."""
    return {
        "status": "ok",
        "api_key_configured": settings.has_api_key,
        "model": settings.gemini_model,
    }


# ---------------------------------------------------------------------------
# Upload endpoint
# ---------------------------------------------------------------------------

@router.post("/upload", response_model=UploadResponse, tags=["mto"])
async def upload_drawing(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
) -> UploadResponse:
    """
    Accept a piping isometric drawing upload and kick off the MTO pipeline.

    - Validates content-type and file size server-side.
    - Returns a job_id immediately; pipeline runs in the background.
    - Poll GET /api/mto/{job_id} for results.
    """
    # ---- Server-side validation ----
    content_type = file.content_type or ""
    if content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type: '{content_type}'. Accepted: PNG, JPEG, WebP, PDF.",
        )

    file_bytes = await file.read()
    if len(file_bytes) > settings.max_file_size_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum allowed size is {settings.max_file_size_mb} MB.",
        )
    if len(file_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    # ---- Create job ----
    filename = file.filename or "upload"
    job = job_store.create_job(filename, content_type, file_bytes)
    logger.info("Created job %s for file '%s' (%d bytes)", job.job_id, filename, len(file_bytes))

    # ---- Schedule pipeline in background ----
    background_tasks.add_task(pipeline.run_pipeline, job.job_id)

    return UploadResponse(
        job_id=job.job_id,
        status=job.status,
        filename=filename,
        message="File accepted. Processing started. Poll GET /api/mto/{job_id} for results.",
    )


# ---------------------------------------------------------------------------
# MTO result endpoint
# ---------------------------------------------------------------------------

@router.get("/mto/{job_id}", response_model=MTOResponse, tags=["mto"])
async def get_mto(job_id: str) -> MTOResponse:
    """
    Return the processing status and MTO data for a job.

    Status values:
      - pending    → job queued, not started yet
      - processing → pipeline running
      - done       → MTO extraction complete; items + summary populated
      - error      → pipeline failed; see 'error' field for details
    """
    job = job_store.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")

    if job.status == "done" and job.result:
        return job.result

    # Still processing or error — return status-only response
    return MTOResponse(
        job_id=job_id,
        status=job.status,
        error=job.error,
    )


# ---------------------------------------------------------------------------
# Uploaded file (preview) endpoint
# ---------------------------------------------------------------------------

@router.get("/mto/{job_id}/file", tags=["mto"])
async def get_drawing_file(job_id: str) -> Response:
    """Serve the original uploaded drawing file so the frontend can preview it."""
    job = job_store.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")

    return Response(
        content=job.file_bytes,
        media_type=job.content_type,
        headers={"Content-Disposition": f'inline; filename="{job.filename}"'},
    )


# ---------------------------------------------------------------------------
# CSV export endpoint
# ---------------------------------------------------------------------------

@router.get("/mto/{job_id}/csv", tags=["mto"])
async def download_csv(job_id: str) -> StreamingResponse:
    """Stream the MTO as a CSV file download."""
    job = job_store.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")

    if job.status != "done" or job.result is None:
        raise HTTPException(
            status_code=409,
            detail=f"Job '{job_id}' is not complete yet (status: {job.status}).",
        )

    csv_content = _generate_csv(job.result)

    filename = f"MTO_{job.result.drawing_meta.drawing_no or job_id}.csv"
    return StreamingResponse(
        iter([csv_content]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _generate_csv(mto: MTOResponse) -> str:
    """Serialise an MTOResponse to a CSV string."""
    output = io.StringIO()
    writer = csv.writer(output)

    # Header metadata block
    meta = mto.drawing_meta
    if meta:
        writer.writerow(["# MATERIAL TAKE-OFF"])
        writer.writerow(["Drawing No.", meta.drawing_no or ""])
        writer.writerow(["Revision", meta.revision or ""])
        writer.writerow(["Line Number", meta.line_number or ""])
        writer.writerow(["NPS", meta.nps or ""])
        writer.writerow(["Material Class", meta.material_class or ""])
        writer.writerow(["Service", meta.service or ""])
        writer.writerow([])

    # MTO table header
    writer.writerow([
        "Item No.", "Category", "Description", "Size NPS",
        "Schedule / Rating", "Material Spec", "End Type",
        "Quantity", "Unit", "Length (m)", "Confidence", "Remarks",
    ])

    # MTO rows
    for item in mto.items:
        writer.writerow([
            item.item_no,
            item.category.value,
            item.description,
            item.size_nps,
            item.schedule_rating or "",
            item.material_spec or "",
            item.end_type.value if item.end_type else "",
            item.quantity,
            item.unit.value,
            item.length_m if item.length_m is not None else "",
            f"{item.confidence:.0%}" if item.confidence is not None else "",
            item.remarks or "",
        ])

    # Summary block
    if mto.summary:
        writer.writerow([])
        writer.writerow(["# SUMMARY"])
        s = mto.summary
        writer.writerow(["Total Pipe Length (m)", s.total_pipe_length_m])
        writer.writerow(["Fittings", s.fittings])
        writer.writerow(["Flanges", s.flanges])
        writer.writerow(["Valves", s.valves])
        writer.writerow(["Gaskets", s.gaskets])
        writer.writerow(["Bolt Sets", s.bolt_sets])
        writer.writerow(["Supports", s.supports])
        writer.writerow(["Field Welds", s.field_welds])

    return output.getvalue()
