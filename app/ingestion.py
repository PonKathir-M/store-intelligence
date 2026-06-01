from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import EventRecord
from app.models import EventBatchIn


def ingest_events(db: Session, batch: EventBatchIn) -> dict:
    stored = 0
    duplicates = 0
    errors: list[dict] = []

    for index, event in enumerate(batch.events):
        record = EventRecord(
            event_id=str(event.event_id),
            store_id=event.store_id,
            camera_id=event.camera_id,
            visitor_id=event.visitor_id,
            event_type=event.event_type.value,
            timestamp=event.timestamp,
            zone_id=event.zone_id,
            dwell_ms=event.dwell_ms,
            is_staff=event.is_staff,
            confidence=event.confidence,
            event_metadata=event.metadata.model_dump(),
        )

        try:
            db.add(record)
            db.commit()
            stored += 1
        except IntegrityError:
            db.rollback()
            duplicates += 1
        except Exception as exc:
            db.rollback()
            errors.append(
                {
                    "index": index,
                    "event_id": str(event.event_id),
                    "reason": str(exc),
                }
            )

    return {
        "received": len(batch.events),
        "stored": stored,
        "duplicates": duplicates,
        "failed": len(errors),
        "errors": errors,
    }