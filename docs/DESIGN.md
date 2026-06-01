
## Overview

This project implements a Store Intelligence system that converts CCTV-derived visitor behavior into business metrics for a retail store. The system is designed as a pipeline: raw video is processed by a detection layer, structured events are emitted, events are ingested by a FastAPI service, PostgreSQL stores the source data, and API endpoints compute real-time analytics.

The north star metric is offline store conversion rate: the number of visitors who completed a purchase divided by the number of unique visitor sessions. The system therefore treats raw detections as an intermediate signal, not the final result. The final business value comes from session-level metrics such as visitors, zone visits, billing queue activity, purchases, and drop-off.

## Architecture

The project has four main parts:

1. Detection pipeline
2. Event ingestion API
3. Analytics layer
4. Live dashboard

The detection pipeline is located in `pipeline/`. It uses YOLOv8 through Ultralytics to detect people in video frames. OpenCV reads the video, and the pipeline emits structured JSONL events. The current version uses a simple rule-based zone mapper based on frame position. This keeps the first implementation explainable and easy to debug. It can be replaced later with polygon zones from the store layout.

The API is built using FastAPI. It exposes event ingestion, metrics, funnel, heatmap, anomalies, POS import, and health endpoints. Pydantic validates event payloads before they enter storage. SQLAlchemy is used for database access. PostgreSQL runs through Docker Compose.

## Data Flow

The flow is:

```text
CCTV clip
→ YOLO person detection
→ event JSONL
→ /events/ingest
→ PostgreSQL
→ metrics/funnel/heatmap/anomaly endpoints
→ live dashboard