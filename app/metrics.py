from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import EventRecord, POSTransactionRecord


BILLING_ZONES = ["BILLING", "BILLING_COUNTER", "CASHIER", "BILLING_AREA"]


def get_window(metric_date: date | None) -> tuple[datetime, datetime]:
    if metric_date:
        start = datetime.combine(metric_date, time.min, tzinfo=timezone.utc)
        end = datetime.combine(metric_date, time.max, tzinfo=timezone.utc)
        return start, end

    now = datetime.now(timezone.utc)
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return start, now


def find_converted_visitors(
    db: Session,
    store_id: str,
    window_start: datetime,
    window_end: datetime,
) -> set[str]:
    transactions = (
        db.query(POSTransactionRecord)
        .filter(POSTransactionRecord.store_id == store_id)
        .filter(POSTransactionRecord.transaction_timestamp >= window_start)
        .filter(POSTransactionRecord.transaction_timestamp <= window_end)
        .all()
    )

    converted_visitors: set[str] = set()

    for transaction in transactions:
        lookback_start = transaction.transaction_timestamp - timedelta(minutes=5)

        billing_events = (
            db.query(EventRecord)
            .filter(EventRecord.store_id == store_id)
            .filter(EventRecord.is_staff.is_(False))
            .filter(EventRecord.zone_id.in_(BILLING_ZONES))
            .filter(EventRecord.timestamp >= lookback_start)
            .filter(EventRecord.timestamp <= transaction.transaction_timestamp)
            .all()
        )

        for event in billing_events:
            converted_visitors.add(event.visitor_id)

    return converted_visitors


def calculate_store_metrics(
    db: Session,
    store_id: str,
    metric_date: date | None = None,
) -> dict:
    window_start, window_end = get_window(metric_date)

    customer_events_query = (
        db.query(EventRecord)
        .filter(EventRecord.store_id == store_id)
        .filter(EventRecord.is_staff.is_(False))
        .filter(EventRecord.timestamp >= window_start)
        .filter(EventRecord.timestamp <= window_end)
    )

    unique_visitors = (
        customer_events_query.with_entities(EventRecord.visitor_id)
        .distinct()
        .count()
    )

    transaction_count = (
        db.query(POSTransactionRecord)
        .filter(POSTransactionRecord.store_id == store_id)
        .filter(POSTransactionRecord.transaction_timestamp >= window_start)
        .filter(POSTransactionRecord.transaction_timestamp <= window_end)
        .count()
    )

    converted_visitor_ids = find_converted_visitors(
        db=db,
        store_id=store_id,
        window_start=window_start,
        window_end=window_end,
    )

    converted_visitors = len(converted_visitor_ids)

    conversion_rate = (
        round((converted_visitors / unique_visitors) * 100, 2)
        if unique_visitors > 0
        else 0.0
    )

    dwell_rows = (
        customer_events_query.filter(EventRecord.event_type == "ZONE_DWELL")
        .filter(EventRecord.zone_id.isnot(None))
        .with_entities(
            EventRecord.zone_id,
            func.avg(EventRecord.dwell_ms).label("avg_dwell_ms"),
            func.count(EventRecord.event_id).label("event_count"),
        )
        .group_by(EventRecord.zone_id)
        .all()
    )

    avg_dwell_per_zone = {
        row.zone_id: {
            "avg_dwell_ms": round(float(row.avg_dwell_ms or 0), 2),
            "event_count": int(row.event_count),
        }
        for row in dwell_rows
    }

    latest_queue_event = (
        customer_events_query.filter(EventRecord.event_type == "BILLING_QUEUE_JOIN")
        .order_by(EventRecord.timestamp.desc())
        .first()
    )

    current_queue_depth = 0
    if latest_queue_event and latest_queue_event.event_metadata:
        current_queue_depth = latest_queue_event.event_metadata.get("queue_depth") or 0

    queue_join_count = customer_events_query.filter(
        EventRecord.event_type == "BILLING_QUEUE_JOIN"
    ).count()

    queue_abandon_count = customer_events_query.filter(
        EventRecord.event_type == "BILLING_QUEUE_ABANDON"
    ).count()

    abandonment_rate = (
        round((queue_abandon_count / queue_join_count) * 100, 2)
        if queue_join_count > 0
        else 0.0
    )

    last_event = (
        db.query(EventRecord)
        .filter(EventRecord.store_id == store_id)
        .filter(EventRecord.timestamp >= window_start)
        .filter(EventRecord.timestamp <= window_end)
        .order_by(EventRecord.timestamp.desc())
        .first()
    )

    return {
        "store_id": store_id,
        "window": {
            "start": window_start.isoformat(),
            "end": window_end.isoformat(),
        },
        "unique_visitors": unique_visitors,
        "transactions": transaction_count,
        "converted_visitors": converted_visitors,
        "converted_visitor_ids": sorted(converted_visitor_ids),
        "conversion_rate_pct": conversion_rate,
        "avg_dwell_per_zone": avg_dwell_per_zone,
        "current_queue_depth": current_queue_depth,
        "queue_join_count": queue_join_count,
        "queue_abandon_count": queue_abandon_count,
        "abandonment_rate_pct": abandonment_rate,
        "last_event_timestamp": last_event.timestamp.isoformat() if last_event else None,
    }