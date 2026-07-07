"""
Post-processor: validates the raw LLM output through Pydantic models,
derives missing items (gaskets / bolts from flanged joints), normalises
units, and computes summary totals.
"""
from __future__ import annotations

import logging
from typing import Any

from app.models.mto import (
    Category,
    DrawingMeta,
    EndType,
    MTOItem,
    MTOResponse,
    MTOSummary,
    Unit,
)

logger = logging.getLogger(__name__)


def postprocess(raw: dict[str, Any], job_id: str) -> MTOResponse:
    """
    Validate, enrich, and summarise raw LLM extraction output.

    Steps:
      1. Parse drawing_meta via DrawingMeta.
      2. Parse and validate each item via MTOItem.
      3. Derive gasket + bolt rows for any flanged joints not already present.
      4. Recompute summary totals.
      5. Return a complete MTOResponse.

    Args:
        raw:    Raw dict from the extractor (LLM or mock).
        job_id: UUID of the job (included in the response).

    Returns:
        MTOResponse with validated data.
    """
    # 1. Parse metadata
    meta_raw: dict[str, Any] = raw.get("drawing_meta", {})
    drawing_meta = DrawingMeta(**meta_raw)

    # 2. Parse items (skip malformed rows with a warning)
    items: list[MTOItem] = []
    for idx, item_raw in enumerate(raw.get("items", [])):
        try:
            items.append(MTOItem(**item_raw))
        except Exception as exc:
            logger.warning("Skipping malformed item #%d: %s — %s", idx + 1, item_raw, exc)

    # 3. Derive gaskets and bolts from flanged joints if not already present
    items = _derive_joint_consumables(items)

    # 4. Renumber items sequentially after any additions
    for i, item in enumerate(items, start=1):
        item.item_no = i

    # 5. Compute summary
    summary = _compute_summary(items, raw.get("summary", {}))

    return MTOResponse(
        job_id=job_id,
        status="done",
        drawing_meta=drawing_meta,
        items=items,
        summary=summary,
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _derive_joint_consumables(items: list[MTOItem]) -> list[MTOItem]:
    """
    For every flanged joint inferred from flanges + flanged valves,
    ensure there is exactly one GASKET row and one BOLT row.

    The convention is:
      • Each pair of mating flanges = 1 joint → 1 gasket + 1 bolt set
      • Each flanged valve with 2 flanged ends = 2 joints
      • If the LLM already added gaskets/bolts, we respect the count
        and only add rows if both are entirely missing.
    """
    # Count flanged joint count
    flange_count = sum(
        int(item.quantity)
        for item in items
        if item.category == Category.FLANGE
    )
    flanged_valve_count = sum(
        int(item.quantity)
        for item in items
        if item.category == Category.VALVE and item.end_type == EndType.FLGD
    )
    # Flanged valves each consume 2 flanges (one each side)
    joint_count = (flange_count + flanged_valve_count * 2) // 2

    if joint_count == 0:
        return items

    has_gaskets = any(i.category == Category.GASKET for i in items)
    has_bolts = any(i.category == Category.BOLT for i in items)

    # Determine representative size/rating from flanges
    flange_items = [i for i in items if i.category == Category.FLANGE]
    representative = flange_items[0] if flange_items else None
    nps = representative.size_nps if representative else '??"'
    rating = representative.schedule_rating if representative else "CL150"

    if not has_gaskets:
        items.append(
            MTOItem(
                item_no=len(items) + 1,
                category=Category.GASKET,
                description=f"Spiral Wound Gasket, SS316/Graphite, ASME B16.20",
                size_nps=nps,
                schedule_rating=rating,
                material_spec="SS316/Graphite",
                end_type=EndType.FLGD,
                quantity=float(joint_count),
                unit=Unit.EA,
                confidence=0.88,
                remarks=f"{joint_count} flanged joint(s) — derived by post-processor",
            )
        )
        logger.info("Derived %d gasket(s) from %d flanged joints.", joint_count, joint_count)

    if not has_bolts:
        items.append(
            MTOItem(
                item_no=len(items) + 1,
                category=Category.BOLT,
                description="Stud Bolt Set with Hex Nuts, ASME B18.2.1",
                size_nps=nps,
                schedule_rating=rating,
                material_spec="ASTM A193 Gr.B7 / ASTM A194 Gr.2H",
                end_type=EndType.FLGD,
                quantity=float(joint_count),
                unit=Unit.SET,
                confidence=0.88,
                remarks=f"{joint_count} flanged joint(s) — derived by post-processor",
            )
        )
        logger.info("Derived %d bolt set(s) from %d flanged joints.", joint_count, joint_count)

    return items


def _compute_summary(items: list[MTOItem], raw_summary: dict[str, Any]) -> MTOSummary:
    """Recompute summary totals from the validated items list."""
    total_pipe_m = sum(
        (item.length_m or 0.0)
        for item in items
        if item.category == Category.PIPE
    )
    fittings = sum(int(i.quantity) for i in items if i.category == Category.FITTING)
    flanges = sum(int(i.quantity) for i in items if i.category == Category.FLANGE)
    valves = sum(int(i.quantity) for i in items if i.category == Category.VALVE)
    gaskets = sum(int(i.quantity) for i in items if i.category == Category.GASKET)
    bolt_sets = sum(int(i.quantity) for i in items if i.category == Category.BOLT)
    supports = sum(int(i.quantity) for i in items if i.category == Category.SUPPORT)
    field_welds = int(raw_summary.get("field_welds", 0))

    return MTOSummary(
        total_pipe_length_m=round(total_pipe_m, 3),
        fittings=fittings,
        flanges=flanges,
        valves=valves,
        gaskets=gaskets,
        bolt_sets=bolt_sets,
        supports=supports,
        field_welds=field_welds,
    )
