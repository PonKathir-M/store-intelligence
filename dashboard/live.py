import argparse
import time

import requests
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.table import Table


console = Console()


def fetch_json(url: str) -> dict:
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    return response.json()


def build_dashboard(api_url: str, store_id: str, metric_date: str | None):
    query = f"?metric_date={metric_date}" if metric_date else ""

    metrics = fetch_json(f"{api_url}/stores/{store_id}/metrics{query}")
    anomalies = fetch_json(f"{api_url}/stores/{store_id}/anomalies{query}")
    health = fetch_json(f"{api_url}/health")

    table = Table(title=f"Store Intelligence Live Dashboard - {store_id}")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("Unique visitors", str(metrics.get("unique_visitors", 0)))
    table.add_row("Transactions", str(metrics.get("transactions", 0)))
    table.add_row("Converted visitors", str(metrics.get("converted_visitors", 0)))
    table.add_row("Conversion rate", f"{metrics.get('conversion_rate_pct', 0)}%")
    table.add_row("Current queue depth", str(metrics.get("current_queue_depth", 0)))
    table.add_row("Queue abandonment", f"{metrics.get('abandonment_rate_pct', 0)}%")
    table.add_row("Last event", str(metrics.get("last_event_timestamp")))

    store_health = health.get("stores", {}).get(store_id, {})
    table.add_row("Feed status", str(store_health.get("feed_status", "UNKNOWN")))
    table.add_row("Lag minutes", str(store_health.get("lag_minutes", "NA")))

    anomaly_table = Table(title="Active Anomalies")
    anomaly_table.add_column("Type", style="magenta")
    anomaly_table.add_column("Severity", style="yellow")
    anomaly_table.add_column("Action", style="white")

    active_anomalies = anomalies.get("anomalies", [])

    if active_anomalies:
        for anomaly in active_anomalies:
            anomaly_table.add_row(
                str(anomaly.get("type")),
                str(anomaly.get("severity")),
                str(anomaly.get("suggested_action")),
            )
    else:
        anomaly_table.add_row("None", "-", "-")

    wrapper = Table.grid(expand=True)
    wrapper.add_row(table)
    wrapper.add_row(anomaly_table)

    return Panel(wrapper, title="Apex Retail Store Intelligence", border_style="blue")


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--api-url", default="http://127.0.0.1:8000")
    parser.add_argument("--store-id", default="ST1008")
    parser.add_argument("--metric-date", default=None)
    parser.add_argument("--refresh-seconds", type=int, default=2)
    return parser.parse_args()


def main():
    args = parse_args()

    with Live(
        build_dashboard(args.api_url, args.store_id, args.metric_date),
        refresh_per_second=2,
        console=console,
        screen=True,
    ) as live:
        while True:
            live.update(build_dashboard(args.api_url, args.store_id, args.metric_date))
            time.sleep(args.refresh_seconds)


if __name__ == "__main__":
    main()