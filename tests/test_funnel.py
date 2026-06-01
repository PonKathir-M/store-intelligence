 
from tests.test_ingestion import valid_event


def test_funnel_reentry_does_not_double_count_visitor(client):
    entry = valid_event("44444444-4444-4444-8444-444444444444")
    entry["visitor_id"] = "VIS_REENTRY"
    entry["event_type"] = "ENTRY"

    reentry = valid_event("55555555-5555-4555-8555-555555555555")
    reentry["visitor_id"] = "VIS_REENTRY"
    reentry["event_type"] = "REENTRY"
    reentry["timestamp"] = "2026-04-10T12:10:00Z"

    client.post("/events/ingest", json={"events": [entry, reentry]})

    response = client.get("/stores/ST1008/funnel?metric_date=2026-04-10")

    assert response.status_code == 200
    stages = {stage["name"]: stage for stage in response.json()["stages"]}
    assert stages["entry"]["count"] == 1