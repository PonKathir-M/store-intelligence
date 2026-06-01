 
def valid_event(event_id="11111111-1111-4111-8111-111111111111"):
    return {
        "event_id": event_id,
        "store_id": "ST1008",
        "camera_id": "CAM_ENTRY_01",
        "visitor_id": "VIS_001",
        "event_type": "ENTRY",
        "timestamp": "2026-04-10T12:00:00Z",
        "zone_id": None,
        "dwell_ms": 0,
        "is_staff": False,
        "confidence": 0.95,
        "metadata": {
            "queue_depth": None,
            "sku_zone": None,
            "session_seq": 1,
        },
    }


def test_ingest_stores_event(client):
    response = client.post("/events/ingest", json={"events": [valid_event()]})

    assert response.status_code == 200
    body = response.json()
    assert body["received"] == 1
    assert body["stored"] == 1
    assert body["duplicates"] == 0
    assert body["failed"] == 0


def test_ingest_is_idempotent_by_event_id(client):
    payload = {"events": [valid_event()]}

    first = client.post("/events/ingest", json=payload)
    second = client.post("/events/ingest", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["stored"] == 0
    assert second.json()["duplicates"] == 1


def test_ingest_rejects_invalid_event_type(client):
    event = valid_event()
    event["event_type"] = "BAD_EVENT"

    response = client.post("/events/ingest", json={"events": [event]})

    assert response.status_code == 422