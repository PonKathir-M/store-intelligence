from datetime import date

from sqlalchemy.orm import Session

from app.database import EventRecord
from app.metrics import BILLING_ZONES, find_converted_visitors, get_window


ZONE_VISIT_EVENTS = ["ZONE_ENTER", "ZONE_DWELL"]
BILLING_EVENTS = ["BILLING_QUEUE_JOIN", "ZONE_ENTER", "ZONE_DWELL"]


def pct_drop(previous_count: int, current_count: int) -> float:
    if previous_count == 0:
        return 0.0
    return round(((previous_count - current_count) / previous_count) * 100, 2)


def calculate_store_funnel(
    db: Session,
    store_id: str,
    metric_date: date | None = None,
) -> dict:
    window_start, window_end = get_window(metric_date)

    events = (
        db.query(EventRecord)
        .filter(EventRecord.store_id == store_id)
        .filter(EventRecord.is_staff.is_(False))
        .filter(EventRecord.timestamp >= window_start)
        .filter(EventRecord.timestamp <= window_end)
        .all()
    )

    entry_visitors: set[str] = set()
    zone_visit_visitors: set[str] = set()
    billing_visitors: set[str] = set()

    for event in events:
        if event.event_type in ["ENTRY", "REENTRY"]:
            entry_visitors.add(event.visitor_id)

        if event.event_type in ZONE_VISIT_EVENTS and event.zone_id not in [None, *BILLING_ZONES]:
            zone_visit_visitors.add(event.visitor_id)

        if event.zone_id in BILLING_ZONES:
            billing_visitors.add(event.visitor_id)

        if event.event_type == "BILLING_QUEUE_JOIN":
            billing_visitors.add(event.visitor_id)

    converted_visitors = find_converted_visitors(
        db=db,
        store_id=store_id,
        window_start=window_start,
        window_end=window_end,
    )

    entry_count = len(entry_visitors)
    zone_visit_count = len(zone_visit_visitors)
    billing_count = len(billing_visitors)
    purchase_count = len(converted_visitors)

    stages = [
        {
            "name": "entry",
            "count": entry_count,
            "dropoff_pct": 0.0,
        },
        {
            "name": "zone_visit",
            "count": zone_visit_count,
            "dropoff_pct": pct_drop(entry_count, zone_visit_count),
        },
        {
            "name": "billing_queue",
            "count": billing_count,
            "dropoff_pct": pct_drop(zone_visit_count, billing_count),
        },
        {
            "name": "purchase",
            "count": purchase_count,
            "dropoff_pct": pct_drop(billing_count, purchase_count),
        },
    ]

    return {
        "store_id": store_id,
        "window": {
            "start": window_start.isoformat(),
            "end": window_end.isoformat(),
        },
        "unit": "visitor_session",
        "stages": stages,
        "visitor_sets": {
            "entry": sorted(entry_visitors),
            "zone_visit": sorted(zone_visit_visitors),
            "billing_queue": sorted(billing_visitors),
            "purchase": sorted(converted_visitors),
        },
    }