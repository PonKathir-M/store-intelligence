from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import EventRecord
from app.metrics import BILLING_ZONES, get_window


def confidence_label(session_count: int) -> str:
    if session_count < 20:
        return "LOW"
    return "HIGH"


def calculate_heat_score(
    visits: int,
    avg_dwell_ms: float,
    max_visits: int,
    max_avg_dwell_ms: float,
) -> int:
    visit_score = (visits / max_visits) * 60 if max_visits > 0 else 0
    dwell_score = (avg_dwell_ms / max_avg_dwell_ms) * 40 if max_avg_dwell_ms > 0 else 0
    return round(min(100, visit_score + dwell_score))


def calculate_store_heatmap(
    db: Session,
    store_id: str,
    metric_date: date | None = None,
) -> dict:
    window_start, window_end = get_window(metric_date)

    base_query = (
        db.query(EventRecord)
        .filter(EventRecord.store_id == store_id)
        .filter(EventRecord.is_staff.is_(False))
        .filter(EventRecord.timestamp >= window_start)
        .filter(EventRecord.timestamp <= window_end)
    )

    session_count = base_query.with_entities(EventRecord.visitor_id).distinct().count()

    zone_rows = (
        base_query.filter(EventRecord.zone_id.isnot(None))
        .filter(~EventRecord.zone_id.in_(BILLING_ZONES))
        .with_entities(
            EventRecord.zone_id,
            func.count(func.distinct(EventRecord.visitor_id)).label("visits"),
            func.avg(EventRecord.dwell_ms).label("avg_dwell_ms"),
        )
        .group_by(EventRecord.zone_id)
        .all()
    )

    max_visits = max([int(row.visits) for row in zone_rows], default=0)
    max_avg_dwell_ms = max([float(row.avg_dwell_ms or 0) for row in zone_rows], default=0)

    zones = []

    for row in zone_rows:
        visits = int(row.visits)
        avg_dwell_ms = round(float(row.avg_dwell_ms or 0), 2)

        zones.append(
            {
                "zone_id": row.zone_id,
                "visits": visits,
                "avg_dwell_ms": avg_dwell_ms,
                "heat_score": calculate_heat_score(
                    visits=visits,
                    avg_dwell_ms=avg_dwell_ms,
                    max_visits=max_visits,
                    max_avg_dwell_ms=max_avg_dwell_ms,
                ),
                "data_confidence": confidence_label(session_count),
            }
        )

    zones.sort(key=lambda item: item["heat_score"], reverse=True)

    return {
        "store_id": store_id,
        "window": {
            "start": window_start.isoformat(),
            "end": window_end.isoformat(),
        },
        "session_count": session_count,
        "data_confidence": confidence_label(session_count),
        "zones": zones,
    }