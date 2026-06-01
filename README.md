# Store Intelligence API

This project is an end-to-end Store Intelligence system for the Purplle/Apex Retail engineering challenge. It starts from CCTV-derived visitor events, ingests them into a production-aware API, correlates them with POS transactions, and exposes business metrics such as visitors, conversion rate, dwell time, queue depth, funnel drop-off, heatmap scores, anomalies, and feed health.

## Tech Stack

- Python 3.12
- FastAPI
- PostgreSQL
- SQLAlchemy
- Pydantic
- Docker Compose
- YOLOv8 via Ultralytics
- OpenCV
- pytest
- Rich terminal dashboard

## Setup in 5 Commands

```powershell
git clone <repo-url>
cd store-intelligence
docker compose up --build
python -m pipeline.validate_events --events data/events/detected_events.jsonl
python -m pipeline.replay --events data/events/detected_events.jsonl