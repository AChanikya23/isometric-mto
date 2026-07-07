"""
Pre-processor: normalises uploaded files into a base64-encoded PNG
suitable for passing to a vision LLM.

Supports:
  • JPEG / PNG  — resize & enhance if needed
  • PDF         — render first page to PNG via pdf2image (requires poppler)
"""
from __future__ import annotations

import base64
import io
import logging
from pathlib import Path

from PIL import Image, ImageEnhance

logger = logging.getLogger(__name__)

# Max dimension we send to the LLM (Gemini handles up to 3072px but
# larger images use more tokens and slow inference)
MAX_DIMENSION = 2048
MIN_DIMENSION = 768  # upscale tiny images so text is legible


def _enhance_image(img: Image.Image) -> Image.Image:
    """Sharpen and increase contrast slightly to aid OCR / LLM text reading."""
    img = ImageEnhance.Sharpness(img).enhance(1.5)
    img = ImageEnhance.Contrast(img).enhance(1.2)
    return img


def _resize_image(img: Image.Image) -> Image.Image:
    """Resize to stay within MAX_DIMENSION while preserving aspect ratio."""
    w, h = img.size
    max_side = max(w, h)
    min_side = min(w, h)

    if max_side > MAX_DIMENSION:
        scale = MAX_DIMENSION / max_side
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    elif min_side < MIN_DIMENSION:
        scale = MIN_DIMENSION / min_side
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)

    return img


def _image_to_base64(img: Image.Image) -> str:
    """Convert PIL Image to base64-encoded PNG string."""
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def preprocess_image(file_bytes: bytes, content_type: str) -> tuple[str, str]:
    """
    Pre-process an uploaded file into a base64 PNG for LLM ingestion.

    Args:
        file_bytes:   Raw bytes of the uploaded file.
        content_type: MIME type, e.g. 'image/png', 'image/jpeg', 'application/pdf'.

    Returns:
        (base64_string, mime_type) — mime_type is always 'image/png'.

    Raises:
        ValueError: if the content type is not supported or file is unreadable.
    """
    try:
        if content_type == "application/pdf":
            img = _preprocess_pdf(file_bytes)
        elif content_type in ("image/png", "image/jpeg", "image/jpg", "image/webp"):
            img = _preprocess_raster(file_bytes)
        else:
            raise ValueError(f"Unsupported content type: {content_type}")

        img = _resize_image(img)
        img = _enhance_image(img)

        # Ensure RGB (LLMs don't need alpha)
        if img.mode != "RGB":
            img = img.convert("RGB")

        b64 = _image_to_base64(img)
        logger.info("Pre-processing complete: %dx%d px, base64 len=%d", img.width, img.height, len(b64))
        return b64, "image/png"

    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"Failed to pre-process file: {exc}") from exc


def _preprocess_raster(file_bytes: bytes) -> Image.Image:
    """Load a raster image (PNG/JPEG) from bytes."""
    return Image.open(io.BytesIO(file_bytes))


def _preprocess_pdf(file_bytes: bytes) -> Image.Image:
    """
    Render the first page of a PDF to a PIL Image.

    Requires poppler to be installed (pdf2image uses pdftoppm under the hood).
    Falls back to a blank placeholder if poppler is not available.
    """
    try:
        from pdf2image import convert_from_bytes  # type: ignore

        pages = convert_from_bytes(file_bytes, dpi=200, first_page=1, last_page=1)
        if not pages:
            raise ValueError("PDF has no renderable pages.")
        logger.info("PDF rendered: %d page(s) extracted, using first page.", len(pages))
        return pages[0]

    except ImportError:
        logger.warning(
            "pdf2image / poppler not available. Returning placeholder image for PDF."
        )
        # Return a white placeholder so the pipeline can continue with a mock
        img = Image.new("RGB", (800, 600), color=(255, 255, 255))
        return img
    except Exception as exc:
        raise ValueError(f"PDF rendering failed: {exc}") from exc
