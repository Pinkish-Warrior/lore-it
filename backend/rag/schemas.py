"""JSON schemas for Claude's structured outputs (output_config.format).

They describe only the fields Claude writes, matching the response models in
api/models.py (the pipeline adds `sources` to Troubleshoot itself). With a
schema the API returns exactly this JSON, so a reply can't come back as prose,
fenced code or a different shape.
"""

_STRINGS = {"type": "array", "items": {"type": "string"}}

TROUBLESHOOT_SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string"},
        "steps": _STRINGS,
        "escalate_if": _STRINGS,
        "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
        "note": {"type": "string"},
    },
    "required": ["answer", "steps", "escalate_if", "confidence"],
    "additionalProperties": False,
}

ESCALATE_SCHEMA = {
    "type": "object",
    "properties": {
        "complexity": {"type": "string", "enum": ["low", "medium", "high"]},
        "recommendation": {"type": "string", "enum": ["resolve", "escalate", "escalate-urgent"]},
        "reason": {"type": "string"},
        "escalation_note": {"type": "string"},
        "capture_before_escalating": _STRINGS,
    },
    "required": ["complexity", "recommendation", "reason", "escalation_note", "capture_before_escalating"],
    "additionalProperties": False,
}

TRANSLATE_SCHEMA = {
    "type": "object",
    "properties": {
        "plain_text": {"type": "string"},
        "tone_used": {"type": "string", "enum": ["patient", "firm", "brief"]},
    },
    "required": ["plain_text", "tone_used"],
    "additionalProperties": False,
}

ENUM_FIELDS = ("confidence", "complexity", "recommendation", "tone_used")
