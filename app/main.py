from datetime import date
from fastapi import Depends, FastAPI, File, UploadFile
from sqlalchemy.orm import Session
from app.metrics import calculate_store_metrics
from app.pos import import_pos_csv
from app.database import SessionLocal, create_tables
from app.ingestion import ingest_events
from app.models import EventBatchIn, IngestResponse
from app.funnel import calculate_store_funnel
from app.heatmap import calculate_store_heatmap
from app.anomalies import calculate_store_anomalies
from app.health import get_health_status

app = FastAPI(
    title="Store Intelligence API",
    description="API for ingesting store CCTV events and computing retail analytics.",
    version="0.1.0",
)


@app.on_event("startup")
def startup():
    create_tables()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    return get_health_status(db)


@app.post("/events/ingest", response_model=IngestResponse)
def ingest_event_batch(batch: EventBatchIn, db: Session = Depends(get_db)):
    return ingest_events(db, batch)

@app.post("/pos/import")
async def import_pos_transactions(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    file_bytes = await file.read()
    return import_pos_csv(db, file_bytes)

@app.get("/stores/{store_id}/metrics")
def get_store_metrics(
    store_id: str,
    metric_date: date | None = None,
    db: Session = Depends(get_db),
):
    return calculate_store_metrics(db, store_id, metric_date)

@app.get("/stores/{store_id}/funnel")
def get_store_funnel(
    store_id: str,
    metric_date: date | None = None,
    db: Session = Depends(get_db),
):
    return calculate_store_funnel(db, store_id, metric_date)

@app.get("/stores/{store_id}/heatmap")
def get_store_heatmap(
    store_id: str,
    metric_date: date | None = None,
    db: Session = Depends(get_db),
):
    return calculate_store_heatmap(db, store_id, metric_date)

@app.get("/stores/{store_id}/anomalies")
def get_store_anomalies(
    store_id: str,
    metric_date: date | None = None,
    db: Session = Depends(get_db),
):
    return calculate_store_anomalies(db, store_id, metric_date)