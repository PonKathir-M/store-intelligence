
# Choices

## 1. Detection Model Choice

### Options Considered

I considered YOLOv8, YOLOv11, RT-DETR, MediaPipe, and a custom OpenCV-based detector. I also considered using a VLM for zone or staff classification, but decided not to put a VLM in the critical path for the first version.

### What AI Suggested

AI suggested YOLOv8 or YOLOv11 as the fastest practical starting point because the task needs person detection from CCTV footage, not fine-grained object recognition. It also suggested pairing YOLO with ByteTrack or DeepSORT for better tracking.

### What I Chose

I chose YOLOv8 through the Ultralytics package for the initial detection pipeline.

### Why

YOLOv8 is simple to install, has pretrained person detection, runs from Python, and is easy to explain. For this challenge, a working and explainable end-to-end system is more valuable than a complex model that is difficult to debug. YOLOv8 also lets me produce confidence scores, which is important because the challenge explicitly asks not to hide uncertain detections.

### Trade-Offs

The current visitor tracking is simplified. It does not yet solve full cross-camera Re-ID or long-term identity matching. This means the API is stronger than the CV tracking layer. I made this trade-off intentionally so the submission has a complete pipeline, valid events, and correct business metrics first.

## 2. Event Schema Design

### Options Considered

I considered storing raw detections directly, storing only aggregated metrics, or storing structured behavioral events. Raw detections would preserve detail but make analytics harder. Aggregated metrics would be simple but would hide the reasoning path. Structured events are a middle ground.

### What AI Suggested

AI suggested using the challenge event schema closely and making `event_id` the idempotency key. It also suggested keeping confidence and metadata fields even when the first version does not fully use them.

### What I Chose

I chose to validate and store structured events with Pydantic and SQLAlchemy. Every event has a UUID, store ID, camera ID, visitor ID, event type, timestamp, zone, dwell time, staff flag, confidence, and metadata.

### Why

The API endpoints all depend on event-level behavior: metrics need visitor sessions, funnel needs stage transitions, heatmap needs zone dwell, anomalies need queue and dead-zone events, and health needs last event timestamps. Structured events make those calculations auditable.

### Trade-Offs

The schema is stricter than raw JSON logs, so invalid data gets rejected early. This is good for correctness, but it means the detection pipeline must emit valid timestamps, event types, and confidence values. I added a `pipeline.validate_events` script to catch schema problems before replaying events into the API.

## 3. API Architecture Choice

### Options Considered

I considered FastAPI with PostgreSQL, FastAPI with SQLite, and Node.js with Express. SQLite would have been faster to set up, but PostgreSQL looks closer to a production deployment. Node.js would work, but Python fits better because the detection pipeline is also Python-based.

### What AI Suggested

AI suggested FastAPI because the challenge scoring harness has best coverage for Python/FastAPI and because Pydantic validation matches the event-schema-heavy API design.

### What I Chose

I chose FastAPI, SQLAlchemy, and PostgreSQL running through Docker Compose.

### Why

FastAPI gives automatic Swagger documentation, request validation, and simple endpoint development. SQLAlchemy keeps database logic organized. PostgreSQL supports a more production-like setup while still being easy for reviewers to run with `docker compose up`.

### Trade-Offs

Using PostgreSQL adds more setup complexity than SQLite, especially for tests. To keep tests fast and isolated, the test suite overrides the database with SQLite. The application code avoids PostgreSQL-only types where possible, so the same models work in both environments.

## Additional Business Logic Choices

Conversion is calculated by matching POS transactions to visitors who were in the billing zone within five minutes before the transaction timestamp. This follows the challenge requirement and avoids pretending there is a customer ID in the POS data.

The POS CSV is grouped by invoice number because the raw file contains product line items. Counting rows would overstate transaction count. For the Brigade dataset, 101 rows become 24 transactions.

The funnel counts distinct visitor IDs per stage instead of raw events. This prevents re-entry and repeated dwell events from inflating the funnel counts. The heatmap normalizes visit frequency and dwell time into a 0-100 score. The anomaly endpoint uses explainable thresholds rather than opaque ML, which makes the output easier to defend in a short review.