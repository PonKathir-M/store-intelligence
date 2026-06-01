from datetime import datetime, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import EventRecord, check_database_connection


STALE_FEED_MINUTES = 10


def calculate_feed_status(last_event_timestamp: datetime | None) -> dict:
    if last_event_timestamp is None:
        return {
            "status": "NO_EVENTS",
            "lag_minutes": None,
            "warning": None,
        }

    now = datetime.now(timezone.utc)

    if last_event_timestamp.tzinfo is None:
        last_event_timestamp = last_event_timestamp.replace(tzinfo=timezone.utc)

    raw_lag_minutes = round((now - last_event_timestamp).total_seconds() / 60, 2)
    lag_minutes = max(0, raw_lag_minutes)

    if lag_minutes > STALE_FEED_MINUTES:
        return {
            "status": "STALE_FEED",
            "lag_minutes": lag_minutes,
            "warning": f"No events received for more than {STALE_FEED_MINUTES} minutes.",
        }

    return {
        "status": "ACTIVE",
        "lag_minutes": lag_minutes,
        "warning": None,
    }


def get_health_status(db: Session) -> dict:
    database_ok = check_database_connection()

    stores = {}

    if database_ok:
        rows = (
            db.query(
                EventRecord.store_id,
                func.max(EventRecord.timestamp).label("last_event_timestamp"),
            )
            .group_by(EventRecord.store_id)
            .all()
        )

        for row in rows:
            feed = calculate_feed_status(row.last_event_timestamp)
            stores[row.store_id] = {
                "last_event_timestamp": (
                    row.last_event_timestamp.isoformat()
                    if row.last_event_timestamp
                    else None
                ),
                "feed_status": feed["status"],
                "lag_minutes": feed["lag_minutes"],
                "warning": feed["warning"],
            }

    has_stale_feed = any(
        store["feed_status"] == "STALE_FEED" for store in stores.values()
    )

    service_status = "ok"
    if not database_ok:
        service_status = "degraded"
    elif has_stale_feed:
        service_status = "warning"

    return {
        "status": service_status,
        "service": "store-intelligence-api",
        "database": "ok" if database_ok else "unavailable",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "stale_feed_threshold_minutes": STALE_FEED_MINUTES,
        "stores": stores,
    }