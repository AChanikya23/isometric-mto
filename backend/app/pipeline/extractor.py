"""
Extractor: sends the pre-processed drawing image to Google Gemini (vision)
and returns a raw dict conforming to the MTO JSON schema.

If GEMINI_API_KEY is not set, returns a clearly-labelled mock MTO so the
app can run end-to-end without credentials.
"""
from __future__ import annotations

import json
import logging
from typing import Any

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Extraction prompt
# ---------------------------------------------------------------------------
# This prompt is the core of the domain understanding.  It uses precise ASME /
# piping-industry vocabulary to instruct the vision LLM to produce a
# structured MTO from an isometric drawing.
# ---------------------------------------------------------------------------

EXTRACTION_PROMPT = """You are an expert piping engineer and a document-extraction AI.
You will be given an image of a PIPING ISOMETRIC DRAWING (also called an "iso").

Your task is to extract a complete Material Take-Off (MTO) from this drawing.
Return ONLY valid JSON matching the schema I specify. Do NOT include any prose,
markdown fences, or explanations outside the JSON object.

═══════════════════════════════════════════════
DOMAIN CONTEXT
═══════════════════════════════════════════════
A piping isometric is a 2-D engineering drawing that represents a 3-D pipe run
drawn on an isometric axis system (X/Y/Z at 120°).  Key elements you must find:

1. TITLE BLOCK (usually bottom-right or top-right):
   - Drawing number (e.g. ISO-1501-01)
   - Revision (e.g. 0, A, B, 2)
   - Line number  (format: <size>"-<service>-<sequence>-<spec>-<insulation>
                   e.g. 6"-P-1501-A1A-IH)
   - Design pressure / temperature
   - Project name / number
   - Sheet number

2. PIPE ROUTE — the main line(s) drawn as thick single lines.
   Measure / sum the annotated dimension figures (in mm or feet-inches) to get
   total pipe length.  Convert to METRES (1 ft = 0.3048 m; 1 mm = 0.001 m).

3. COMPONENT SYMBOLS — identify each of the following:

   PIPE        Straight segments between fittings/welds. Aggregate all
               dimensions annotated along the route into one PIPE line item
               (or one per size if the drawing has reducers).

   FITTINGS    (ASME B16.9 butt-weld / B16.11 socket-weld / threaded)
     • 90° Elbow LR  — sharp 90° direction change; symbol = curved corner
     • 90° Elbow SR  — sharper radius version
     • 45° Elbow     — 45° direction change
     • Equal Tee     — branch line same size as run
     • Reducing Tee  — branch smaller than run
     • Concentric Reducer — inline size reduction, trapezoid symbol
     • Eccentric Reducer  — offset trapezoid (flat top or bottom)
     • End Cap       — closed pipe end
     • Weldolet / Sockolet / Threadolet — small branch fittings

   FLANGES     (ASME B16.5, rated by class 150/300/600/900/1500/2500)
     Symbol = short perpendicular tick(s) across the pipe line
     Types: Weld Neck (WN), Slip-On (SO), Blind (BL), Socket-Weld (SW flange)
     Always note the pressure class (CL150, CL300, etc.)

   VALVES      (drawn as a "bowtie" — two triangles point-to-point)
     • Gate valve      — plain bowtie
     • Globe valve     — bowtie with solid circle in centre
     • Check valve     — bowtie with directional flap
     • Ball valve      — bowtie with circle
     • Butterfly valve — bowtie with disc
     Note the connection type (flanged = FLGD, butt-weld = BW)

   GASKETS     One per flanged joint. Derive: count all flange pairs and
               mating flanged valve connections → 1 gasket per joint.
               Typical spec: Spiral Wound, SS316/Graphite, ASME B16.20.

   BOLTS       One SET (stud bolts + hex nuts) per flanged joint.
               Same count as gaskets.
               Typical spec: Stud Bolts ASTM A193 Gr.B7 / Nuts ASTM A194 Gr.2H.

   SUPPORTS    Shoe, guide, anchor, hanger — often tagged PS-01, PS-02, etc.

4. WELD POINTS
   • Shop welds: small filled circle or tick on the line
   • Field welds: marked "FW" — count these separately (bonus field)

═══════════════════════════════════════════════
MATERIAL CONVENTIONS (use these specifications)
═══════════════════════════════════════════════
If the material spec is not explicitly shown on the drawing, infer from the
line number material class or use the most common carbon steel defaults:
  • Pipe:      ASTM A106 Gr.B (seamless carbon steel)
  • Fittings:  ASTM A234 WPB (carbon steel butt-weld)
  • Flanges:   ASTM A105 (carbon steel forged)
  • Valves:    Body A216 WCB (carbon steel cast)
  • Gaskets:   Spiral Wound, SS316/Graphite, ASME B16.20
  • Bolts:     ASTM A193 Gr.B7 studs / ASTM A194 Gr.2H nuts

If the line number suggests stainless (e.g. service code S, or spec class
containing 316): use A312 TP316L (pipe), A182 F316L (forged), A403 WP316L (fittings).

NPS (Nominal Pipe Size) is always in INCHES (e.g. "6\"", "4\"", "2\"").
Schedule: SCH 10 / SCH 20 / SCH 40 / SCH 80 / SCH 160 / STD / XS / XXS.

═══════════════════════════════════════════════
OUTPUT SCHEMA (return ONLY this JSON object)
═══════════════════════════════════════════════
{
  "drawing_meta": {
    "drawing_no":        string or null,
    "revision":          string or null,
    "line_number":       string or null,
    "nps":               string or null,   // dominant pipe size
    "material_class":    string or null,
    "service":           string or null,
    "design_pressure":   string or null,
    "design_temperature":string or null,
    "project":           string or null,
    "sheet":             string or null
  },
  "items": [
    {
      "item_no":         integer,           // sequential 1, 2, 3 …
      "category":        "PIPE"|"FITTING"|"FLANGE"|"VALVE"|"GASKET"|"BOLT"|"SUPPORT"|"INSTRUMENT",
      "description":     string,            // full engineering description
      "size_nps":        string,            // e.g. "6\"" or "6\"x4\""
      "schedule_rating": string or null,    // e.g. "SCH 40", "CL150"
      "material_spec":   string or null,    // e.g. "ASTM A106 Gr.B"
      "end_type":        "BW"|"SW"|"THD"|"FLGD"|"BE"|"PE"|null,
      "quantity":        number,
      "unit":            "M"|"EA"|"SET",
      "length_m":        number or null,    // PIPE only, in metres
      "confidence":      number,            // 0.0 – 1.0
      "remarks":         string or null
    }
  ],
  "summary": {
    "total_pipe_length_m": number,
    "fittings":            integer,
    "flanges":             integer,
    "valves":              integer,
    "gaskets":             integer,
    "bolt_sets":           integer,
    "supports":            integer,
    "field_welds":         integer
  }
}

═══════════════════════════════════════════════
RULES
═══════════════════════════════════════════════
• If you cannot read a field clearly, set it to null and assign low confidence.
• Do NOT invent items that are not visible or inferable.
• Aggregate all pipe of the same size/spec into ONE PIPE row (unit = M, length_m = total metres).
• Gaskets and bolts MUST be derived even if not drawn: count flanged joints and add one row each.
• For each item, assign confidence: 0.9+ = clearly visible, 0.7–0.9 = inferred, <0.7 = uncertain.
• Return ONLY the JSON — no markdown, no extra text.
"""


# ---------------------------------------------------------------------------
# JSON schema passed to Gemini's response_schema (structured output)
# ---------------------------------------------------------------------------

RESPONSE_SCHEMA = {
    "type": "object",
    "required": ["drawing_meta", "items", "summary"],
    "properties": {
        "drawing_meta": {
            "type": "object",
            "properties": {
                "drawing_no":         {"type": "string", "nullable": True},
                "revision":           {"type": "string", "nullable": True},
                "line_number":        {"type": "string", "nullable": True},
                "nps":                {"type": "string", "nullable": True},
                "material_class":     {"type": "string", "nullable": True},
                "service":            {"type": "string", "nullable": True},
                "design_pressure":    {"type": "string", "nullable": True},
                "design_temperature": {"type": "string", "nullable": True},
                "project":            {"type": "string", "nullable": True},
                "sheet":              {"type": "string", "nullable": True},
            },
        },
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["item_no", "category", "description", "size_nps", "quantity", "unit", "confidence"],
                "properties": {
                    "item_no":         {"type": "integer"},
                    "category":        {"type": "string", "enum": ["PIPE", "FITTING", "FLANGE", "VALVE", "GASKET", "BOLT", "SUPPORT", "INSTRUMENT"]},
                    "description":     {"type": "string"},
                    "size_nps":        {"type": "string"},
                    "schedule_rating": {"type": "string", "nullable": True},
                    "material_spec":   {"type": "string", "nullable": True},
                    "end_type":        {"type": "string", "nullable": True},
                    "quantity":        {"type": "number"},
                    "unit":            {"type": "string", "enum": ["M", "EA", "SET"]},
                    "length_m":        {"type": "number", "nullable": True},
                    "confidence":      {"type": "number"},
                    "remarks":         {"type": "string", "nullable": True},
                },
            },
        },
        "summary": {
            "type": "object",
            "properties": {
                "total_pipe_length_m": {"type": "number"},
                "fittings":            {"type": "integer"},
                "flanges":             {"type": "integer"},
                "valves":              {"type": "integer"},
                "gaskets":             {"type": "integer"},
                "bolt_sets":           {"type": "integer"},
                "supports":            {"type": "integer"},
                "field_welds":         {"type": "integer"},
            },
        },
    },
}


# ---------------------------------------------------------------------------
# Mock MTO — returned when no API key is configured
# ---------------------------------------------------------------------------

MOCK_MTO: dict[str, Any] = {
    "drawing_meta": {
        "drawing_no": "ISO-1501-01",
        "revision": "2",
        "line_number": '6"-P-1501-A1A-IH',
        "nps": '6"',
        "material_class": "A1A",
        "service": "Process",
        "design_pressure": "50 bar(g)",
        "design_temperature": "250°C",
        "project": "MOCK-PROJECT-001",
        "sheet": "1 of 1",
    },
    "items": [
        {
            "item_no": 1,
            "category": "PIPE",
            "description": "Pipe, Seamless, BE, ASME B36.10M",
            "size_nps": '6"',
            "schedule_rating": "SCH 40",
            "material_spec": "ASTM A106 Gr.B",
            "end_type": "BE",
            "quantity": 1,
            "unit": "M",
            "length_m": 18.45,
            "confidence": 0.95,
            "remarks": "MOCK DATA — set GEMINI_API_KEY for real extraction",
        },
        {
            "item_no": 2,
            "category": "FITTING",
            "description": "Elbow 90 Deg LR, BW, ASME B16.9",
            "size_nps": '6"',
            "schedule_rating": "SCH 40",
            "material_spec": "ASTM A234 WPB",
            "end_type": "BW",
            "quantity": 4,
            "unit": "EA",
            "length_m": None,
            "confidence": 0.90,
            "remarks": None,
        },
        {
            "item_no": 3,
            "category": "FITTING",
            "description": "Elbow 45 Deg LR, BW, ASME B16.9",
            "size_nps": '6"',
            "schedule_rating": "SCH 40",
            "material_spec": "ASTM A234 WPB",
            "end_type": "BW",
            "quantity": 2,
            "unit": "EA",
            "length_m": None,
            "confidence": 0.88,
            "remarks": None,
        },
        {
            "item_no": 4,
            "category": "FITTING",
            "description": "Equal Tee, BW, ASME B16.9",
            "size_nps": '6"',
            "schedule_rating": "SCH 40",
            "material_spec": "ASTM A234 WPB",
            "end_type": "BW",
            "quantity": 1,
            "unit": "EA",
            "length_m": None,
            "confidence": 0.85,
            "remarks": None,
        },
        {
            "item_no": 5,
            "category": "FITTING",
            "description": "Concentric Reducer, BW, ASME B16.9",
            "size_nps": '6"x4"',
            "schedule_rating": "SCH 40",
            "material_spec": "ASTM A234 WPB",
            "end_type": "BW",
            "quantity": 1,
            "unit": "EA",
            "length_m": None,
            "confidence": 0.83,
            "remarks": None,
        },
        {
            "item_no": 6,
            "category": "FLANGE",
            "description": "Weld Neck Flange, ASME B16.5",
            "size_nps": '6"',
            "schedule_rating": "CL150",
            "material_spec": "ASTM A105",
            "end_type": "BW",
            "quantity": 4,
            "unit": "EA",
            "length_m": None,
            "confidence": 0.87,
            "remarks": None,
        },
        {
            "item_no": 7,
            "category": "VALVE",
            "description": "Gate Valve, Flanged, ASME B16.5",
            "size_nps": '6"',
            "schedule_rating": "CL150",
            "material_spec": "ASTM A216 WCB",
            "end_type": "FLGD",
            "quantity": 1,
            "unit": "EA",
            "length_m": None,
            "confidence": 0.91,
            "remarks": None,
        },
        {
            "item_no": 8,
            "category": "VALVE",
            "description": "Check Valve, Flanged, ASME B16.5",
            "size_nps": '6"',
            "schedule_rating": "CL150",
            "material_spec": "ASTM A216 WCB",
            "end_type": "FLGD",
            "quantity": 1,
            "unit": "EA",
            "length_m": None,
            "confidence": 0.89,
            "remarks": None,
        },
        {
            "item_no": 9,
            "category": "GASKET",
            "description": "Spiral Wound Gasket, SS316/Graphite, ASME B16.20",
            "size_nps": '6"',
            "schedule_rating": "CL150",
            "material_spec": "SS316/Graphite",
            "end_type": "FLGD",
            "quantity": 6,
            "unit": "EA",
            "length_m": None,
            "confidence": 0.92,
            "remarks": "1 per flanged joint — derived",
        },
        {
            "item_no": 10,
            "category": "BOLT",
            "description": "Stud Bolt Set with Hex Nuts, ASME B18.2.1",
            "size_nps": '6"',
            "schedule_rating": "CL150",
            "material_spec": "ASTM A193 Gr.B7 / ASTM A194 Gr.2H",
            "end_type": "FLGD",
            "quantity": 6,
            "unit": "SET",
            "length_m": None,
            "confidence": 0.92,
            "remarks": "1 set per flanged joint — derived",
        },
        {
            "item_no": 11,
            "category": "SUPPORT",
            "description": "Pipe Shoe Support",
            "size_nps": '6"',
            "schedule_rating": None,
            "material_spec": "ASTM A36",
            "end_type": None,
            "quantity": 3,
            "unit": "EA",
            "length_m": None,
            "confidence": 0.75,
            "remarks": "PS-01, PS-02, PS-03",
        },
    ],
    "summary": {
        "total_pipe_length_m": 18.45,
        "fittings": 8,
        "flanges": 4,
        "valves": 2,
        "gaskets": 6,
        "bolt_sets": 6,
        "supports": 3,
        "field_welds": 2,
    },
}


# ---------------------------------------------------------------------------
# Extractor
# ---------------------------------------------------------------------------

def extract_mto(image_b64: str, mime_type: str) -> dict[str, Any]:
    """
    Extract MTO data from a base64-encoded drawing image.

    Tries the Gemini vision API first; falls back to the mock MTO if the API
    key is missing or the call fails.

    Args:
        image_b64: Base64-encoded PNG of the drawing.
        mime_type: MIME type of the image (always 'image/png' after pre-processing).

    Returns:
        dict conforming to the MTO JSON schema.
    """
    from app.config import settings  # local import to allow testing without settings

    if not settings.has_api_key:
        logger.warning("GEMINI_API_KEY not set — returning mock MTO.")
        return _mock_response()

    try:
        return _call_gemini(image_b64, mime_type, settings)
    except Exception as exc:
        logger.error("Gemini extraction failed: %s — falling back to mock.", exc)
        mock = _mock_response()
        mock["drawing_meta"]["drawing_no"] = "EXTRACTION-FAILED"
        mock["items"][0]["remarks"] = f"Gemini API error: {exc}. Showing mock data."
        return mock


def _mock_response() -> dict[str, Any]:
    """Return a deep copy of the mock MTO with the is_mock flag."""
    import copy
    data = copy.deepcopy(MOCK_MTO)
    data["drawing_meta"]["is_mock"] = True
    return data


def _call_gemini(image_b64: str, mime_type: str, settings) -> dict[str, Any]:
    """
    Call the Gemini Vision API with the extraction prompt and return parsed JSON.
    Uses google-generativeai SDK with structured output (response_mime_type=application/json).
    """
    import google.generativeai as genai  # type: ignore

    genai.configure(api_key=settings.gemini_api_key)

    model = genai.GenerativeModel(model_name=settings.gemini_model)

    # Build the multipart message: text prompt + inline image
    image_part = {
        "inline_data": {
            "mime_type": mime_type,
            "data": image_b64,
        }
    }

    generation_config = genai.types.GenerationConfig(
        response_mime_type="application/json",
        temperature=0.1,  # Low temperature for deterministic, structured extraction
        max_output_tokens=8192,
    )

    logger.info("Calling Gemini model: %s", settings.gemini_model)
    response = model.generate_content(
        [EXTRACTION_PROMPT, image_part],
        generation_config=generation_config,
    )

    raw_text = response.text.strip()
    logger.info("Gemini response length: %d chars", len(raw_text))

    # Parse JSON cleanly: find the first { and last } to avoid any markdown fences
    import re
    match = re.search(r"\{.*\}", raw_text, re.DOTALL)
    if match:
        raw_text = match.group(0)

    try:
        data: dict[str, Any] = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        logger.error("JSON parse error. Raw text was:\n%s", raw_text)
        raise exc
    
    data["drawing_meta"]["is_mock"] = False
    return data
