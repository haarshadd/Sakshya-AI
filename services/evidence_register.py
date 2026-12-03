"""Session-local scene documentation helpers; not a forensic evidence system."""
from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timezone


def item_review_flags(item: dict) -> list[str]:
    """Return blank documentation fields for human review, never infer evidence facts."""
    fields = {
        "item_id": "Item identifier",
        "description": "Neutral description",
        "found_location": "Found location",
        "documented_by": "Documented by",
        "observed_at": "Observation date/time",
    }
    return [label for key, label in fields.items() if not str(item.get(key, "")).strip()]


def register_csv(items: list[dict]) -> str:
    """Flatten the register and custody entries into a portable CSV."""
    output = io.StringIO(newline="")
    fields = ["item_id", "description", "found_location", "observed_at", "documented_by",
              "condition_notes", "packaging_or_seal_reference", "storage_location",
              "custody_event", "custody_from", "custody_to", "custody_at", "custody_purpose"]
    writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    for item in items:
        base = {key: item.get(key, "") for key in fields}
        handoffs = item.get("custody_events", []) or [{}]
        for event in handoffs:
            row = dict(base)
            row.update({"custody_event": event.get("event_id", ""),
                        "custody_from": event.get("from_person", ""),
                        "custody_to": event.get("to_person", ""),
                        "custody_at": event.get("recorded_at", ""),
                        "custody_purpose": event.get("purpose", "")})
            writer.writerow(row)
    return output.getvalue()


def register_json(items: list[dict]) -> str:
    return json.dumps({"product": "Sakshya AI", "record_type": "scene_documentation_draft",
                       "exported_at_utc": datetime.now(timezone.utc).isoformat(),
                       "notice": "User-entered draft; not verified evidence or an official chain-of-custody record.",
                       "items": items}, ensure_ascii=False, indent=2)
