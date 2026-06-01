from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.database import EventRecord
from app.heatmap import calculate_store_heatmap
from app.metrics import calculate_store_metrics, get_window


QUEUE_SPIKE_THRESHOLD = 5
CONVERSION_DROP_THRESHOLD_PCT = 20.0
DEAD_ZONE_MINUTES = 30


def severity_for_queue_depth(queue_depth: int) -> str:
    if queue_depth >= 8:
        return "CRITICAL"
    if queue_depth >= QUEUE_SPIKE_THRESHOLD:
        return "WARN"
    return "INFO"


def calculate_store_anomalies(
    db: Session,
    store_id: str,
    metric_date: date | None = None,
) -> dict:
    window_start, window_end = get_window(metric_date)

    metrics = calculate_store_metrics(db, store_id, metric_date)
    heatmap = calculate_store_heatmap(db, store_id, metric_date)

    anomalies = []

    current_queue_depth = metrics["current_queue_depth"]

    if current_queue_depth >= QUEUE_SPIKE_THRESHOLD:
        anomalies.append(
            {
                "type": "BILLING_QUEUE_SPIKE",
                "severity": severity_for_queue_depth(current_queue_depth),
                "message": f"Billing queue depth is {current_queue_depth}.",
                "suggested_action": "Open another billing counter or assign staff to checkout.",
                "evidence": {
                    "current_queue_depth": current_queue_depth,
                    "threshold": QUEUE_SPIKE_THRESHOLD,
                },
            }
        )

    conversion_rate = metrics["conversion_rate_pct"]

    if metrics["unique_visitors"] >= 5 and conversion_rate < CONVERSION_DROP_THRESHOLD_PCT:
        anomalies.append(
            {
                "type": "CONVERSION_DROP",
                "severity": "WARN",
                "message": f"Conversion rate is {conversion_rate}%, below expected threshold.",
                "suggested_action": "Check billing queue, staff availability, and high-dwell zones with low purchase conversion.",
                "evidence": {
                    "conversion_rate_pct": conversion_rate,
                    "threshold_pct": CONVERSION_DROP_THRESHOLD_PCT,
                    "unique_visitors": metrics["unique_visitors"],
                },
            }
        )

    cutoff = window_end - timedelta(minutes=DEAD_ZONE_MINUTES)

    for zone in heatmap["zones"]:
        latest_zone_event = (
            db.query(EventRecord)
            .filter(EventRecord.store_id == store_id)
            .filter(EventRecord.is_staff.is_(False))
            .filter(EventRecord.zone_id == zone["zone_id"])
            .filter(EventRecord.timestamp >= window_start)
            .filter(EventRecord.timestamp <= window_end)
            .order_by(EventRecord.timestamp.desc())
            .first()
        )

        if latest_zone_event and latest_zone_event.timestamp < cutoff:
            anomalies.append(
                {
                    "type": "DEAD_ZONE",
                    "severity": "INFO",
                    "message": f"No recent customer activity in zone {zone['zone_id']}.",
                    "suggested_action": "Review merchandising, signage, or staff engagement for this zone.",
                    "evidence": {
                        "zone_id": zone["zone_id"],
                        "last_seen": latest_zone_event.timestamp.isoformat(),
                        "inactive_minutes": DEAD_ZONE_MINUTES,
                    },
                }
            )

    return {
        "store_id": store_id,
        "window": {
            "start": window_start.isoformat(),
            "end": window_end.isoformat(),
        },
        "anomaly_count": len(anomalies),
        "anomalies": anomalies,
    }