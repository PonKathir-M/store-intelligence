from datetime import datetime, timezone
from io import BytesIO

import pandas as pd
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import POSTransactionRecord


def parse_pos_timestamp(order_date: str, order_time: str) -> datetime:
    value = f"{order_date} {order_time}"
    parsed = datetime.strptime(value, "%d-%m-%Y %H:%M:%S")
    return parsed.replace(tzinfo=timezone.utc)


def import_pos_csv(db: Session, file_bytes: bytes) -> dict:
    df = pd.read_csv(BytesIO(file_bytes))

    required_columns = {
        "invoice_number",
        "order_id",
        "order_date",
        "order_time",
        "store_id",
        "store_name",
        "city",
        "sku",
        "total_amount",
        "NMV",
        "qty",
    }

    missing_columns = required_columns - set(df.columns)
    if missing_columns:
        return {
            "status": "failed",
            "reason": "missing required columns",
            "missing_columns": sorted(missing_columns),
        }

    grouped = (
        df.groupby(
            [
                "invoice_number",
                "order_id",
                "order_date",
                "order_time",
                "store_id",
                "store_name",
                "city",
            ],
            dropna=False,
        )
        .agg(
            item_count=("sku", "count"),
            total_amount=("total_amount", "sum"),
            nmv=("NMV", "sum"),
            quantity=("qty", "sum"),
        )
        .reset_index()
    )

    stored = 0
    duplicates = 0
    errors = []

    for index, row in grouped.iterrows():
        try:
            record = POSTransactionRecord(
                invoice_number=str(row["invoice_number"]),
                order_id=str(row["order_id"]),
                store_id=str(row["store_id"]),
                store_name=str(row["store_name"]),
                city=str(row["city"]),
                transaction_timestamp=parse_pos_timestamp(
                    str(row["order_date"]),
                    str(row["order_time"]),
                ),
                total_amount=float(row["total_amount"]),
                nmv=float(row["nmv"]),
                item_count=int(row["item_count"]),
                quantity=int(row["quantity"]),
            )

            db.add(record)
            db.commit()
            stored += 1

        except IntegrityError:
            db.rollback()
            duplicates += 1

        except Exception as exc:
            db.rollback()
            errors.append(
                {
                    "index": int(index),
                    "invoice_number": str(row.get("invoice_number")),
                    "reason": str(exc),
                }
            )

    return {
        "status": "ok",
        "source_rows": len(df),
        "transactions_found": len(grouped),
        "stored": stored,
        "duplicates": duplicates,
        "failed": len(errors),
        "errors": errors,
    }