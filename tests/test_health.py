# PROMPT:
# Asked AI to generate health endpoint tests for database status and store feed freshness.
#
# CHANGES MADE:
# Kept assertion flexible because feed status depends on event timestamps and current time.

from tests.test_ingestion import valid_event


def test_health_returns_database_and_store_status(client):
    event = valid_event("66666666-6666-4666-8666-666666666666")
    client.post("/events/ingest", json={"events": [event]})

    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["database"] in ["ok", "unavailable"]
    assert "stores" in body
    assert "ST1008" in body["stores"]
    assert "feed_status" in body["stores"]["ST1008"]