"""
Tests for Pydantic model validation.
"""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.models.mto import (
    Category,
    DrawingMeta,
    EndType,
    MTOItem,
    MTOResponse,
    MTOSummary,
    Unit,
)


def _valid_item(**kwargs) -> dict:
    base = {
        "item_no": 1,
        "category": "PIPE",
        "description": "Pipe, Seamless, BE, ASME B36.10M",
        "size_nps": '6"',
        "quantity": 1,
        "unit": "M",
        "length_m": 12.45,
        "confidence": 0.95,
    }
    base.update(kwargs)
    return base


# ---------------------------------------------------------------------------
# DrawingMeta
# ---------------------------------------------------------------------------

def test_drawing_meta_all_null():
    """DrawingMeta should accept all-null fields gracefully."""
    meta = DrawingMeta()
    assert meta.drawing_no is None
    assert meta.is_mock is False


def test_drawing_meta_full():
    meta = DrawingMeta(
        drawing_no="ISO-1501-01",
        revision="2",
        line_number='6"-P-1501-A1A-IH',
        nps='6"',
        material_class="A1A",
        service="Process",
    )
    assert meta.drawing_no == "ISO-1501-01"
    assert meta.nps == '6"'


# ---------------------------------------------------------------------------
# MTOItem
# ---------------------------------------------------------------------------

def test_mto_item_pipe_valid():
    item = MTOItem(**_valid_item())
    assert item.category == Category.PIPE
    assert item.unit == Unit.M
    assert item.length_m == 12.45


def test_mto_item_fitting_valid():
    data = _valid_item(
        category="FITTING",
        description="Elbow 90 Deg LR, BW, ASME B16.9",
        unit="EA",
        quantity=4,
        length_m=None,
        end_type="BW",
    )
    item = MTOItem(**data)
    assert item.category == Category.FITTING
    assert item.end_type == EndType.BW
    assert item.quantity == 4


def test_mto_item_bolt_set():
    data = _valid_item(
        category="BOLT",
        description="Stud Bolt Set",
        unit="SET",
        quantity=6,
        length_m=None,
        end_type="FLGD",
    )
    item = MTOItem(**data)
    assert item.unit == Unit.SET


def test_mto_item_rejects_negative_quantity():
    with pytest.raises(ValidationError):
        MTOItem(**_valid_item(quantity=-1))


def test_mto_item_rejects_invalid_category():
    with pytest.raises(ValidationError):
        MTOItem(**_valid_item(category="WIDGET"))


def test_mto_item_confidence_bounds():
    """Confidence must be between 0 and 1."""
    with pytest.raises(ValidationError):
        MTOItem(**_valid_item(confidence=1.5))
    with pytest.raises(ValidationError):
        MTOItem(**_valid_item(confidence=-0.1))


# ---------------------------------------------------------------------------
# MTOSummary
# ---------------------------------------------------------------------------

def test_summary_valid():
    s = MTOSummary(
        total_pipe_length_m=18.45,
        fittings=8,
        flanges=4,
        valves=2,
        gaskets=4,
        bolt_sets=4,
        supports=3,
        field_welds=2,
    )
    assert s.total_pipe_length_m == 18.45
    assert s.bolt_sets == s.gaskets


def test_summary_defaults_zero():
    s = MTOSummary()
    assert s.fittings == 0
    assert s.total_pipe_length_m == 0.0


# ---------------------------------------------------------------------------
# MTOResponse
# ---------------------------------------------------------------------------

def test_mto_response_pending_status():
    resp = MTOResponse(job_id="abc-123", status="pending")
    assert resp.items == []
    assert resp.summary is None
    assert resp.drawing_meta is None
