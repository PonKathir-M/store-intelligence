 
from tests.test_ingestion import valid_event


def test_metrics_empty_store(client):
    response = client.get("/stores/ST1008/metrics?metric_date=2026-04-10")

    assert response.status_code == 200
    body = response.json()
    assert body["unique_visitors"] == 0
    assert body["transactions"] == 0
    assert body["conversion_rate_pct"] == 0.0


def test_metrics_excludes_staff(client):
    event = valid_event("22222222-2222-4222-8222-222222222222")
    event["visitor_id"] = "STAFF_001"
    event["is_staff"] = True

    client.post("/events/ingest", json={"events": [event]})

    response = client.get("/stores/ST1008/metrics?metric_date=2026-04-10")

    assert response.status_code == 200
    assert response.json()["unique_visitors"] == 0


def test_metrics_queue_depth(client):
    event = valid_event("33333333-3333-4333-8333-333333333333")
    event["event_type"] = "BILLING_QUEUE_JOIN"
    event["zone_id"] = "BILLING"
    event["metadata"]["queue_depth"] = 6

    client.post("/events/ingest", json={"events": [event]})

    response = client.get("/stores/ST1008/metrics?metric_date=2026-04-10")

    assert response.status_code == 200
    assert response.json()["current_queue_depth"] == 6