import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4


def iso_timestamp(start_time: datetime, frame_index: int, fps: float) -> str:
    seconds = frame_index / fps if fps else 0
    return (start_time + timedelta(seconds=seconds)).astimezone(timezone.utc).isoformat()


def make_event(
    store_id: str,
    camera_id: str,
    visitor_id: str,
    event_type: str,
    timestamp: str,
    zone_id: str | None = None,
    dwell_ms: int = 0,
    is_staff: bool = False,
    confidence: float = 0.0,
    queue_depth: int | None = None,
    sku_zone: str | None = None,
    session_seq: int | None = None,
) -> dict:
    return {
        "event_id": str(uuid4()),
        "store_id": store_id,
        "camera_id": camera_id,
        "visitor_id": visitor_id,
        "event_type": event_type,
        "timestamp": timestamp,
        "zone_id": zone_id,
        "dwell_ms": dwell_ms,
        "is_staff": is_staff,
        "confidence": round(float(confidence), 4),
        "metadata": {
            "queue_depth": queue_depth,
            "sku_zone": sku_zone,
            "session_seq": session_seq,
        },
    }


def append_jsonl(path: str | Path, event: dict) -> None:
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(event) + "\n")