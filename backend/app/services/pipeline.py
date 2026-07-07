"""
Pipeline orchestrator: ties together pre-processing, extraction, and post-processing.
Called synchronously from the upload endpoint (runs in a background thread via FastAPI).
"""
from __future__ import annotations

import logging

from app.models.mto import MTOResponse
from app.pipeline.extractor import extract_mto
from app.pipeline.postprocessor import postprocess
from app.pipeline.preprocessor import preprocess_image
from app.services import job_store

logger = logging.getLogger(__name__)


def run_pipeline(job_id: str) -> None:
    """
    Execute the full MTO extraction pipeline for a given job.

    This function is designed to be called from a FastAPI BackgroundTask.
    It updates job status in the store at each stage.

    Stages:
      1. Retrieve job data from store.
      2. Pre-process: normalize image / render PDF → base64 PNG.
      3. Extract: call Gemini vision API (or mock).
      4. Post-process: validate Pydantic models, derive consumables, summarise.
      5. Persist result to job store.
    """
    job = job_store.get_job(job_id)
    if job is None:
        logger.error("Pipeline called for unknown job_id: %s", job_id)
        return

    try:
        # Stage 1 — mark as processing
        job_store.update_job_status(job_id, "processing")
        logger.info("[%s] Pipeline started for file: %s", job_id, job.filename)

        # Stage 2 — pre-process
        logger.info("[%s] Pre-processing (%s)…", job_id, job.content_type)
        image_b64, mime_type = preprocess_image(job.file_bytes, job.content_type)

        # Stage 3 — extract
        logger.info("[%s] Extracting MTO…", job_id)
        raw_data = extract_mto(image_b64, mime_type)

        # Stage 4 — post-process
        logger.info("[%s] Post-processing…", job_id)
        result: MTOResponse = postprocess(raw_data, job_id)

        # Stage 5 — persist
        job_store.set_job_done(job_id, result)
        logger.info("[%s] Pipeline complete. %d items extracted.", job_id, len(result.items))

    except Exception as exc:
        logger.exception("[%s] Pipeline failed: %s", job_id, exc)
        job_store.set_job_error(job_id, str(exc))
