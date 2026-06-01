import argparse
import json
from pathlib import Path

import requests


def load_jsonl(path: str):
    with Path(path).open("r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if line:
                yield json.loads(line)


def replay_events(jsonl_path: str, api_url: str, batch_size: int):
    batch = []
    total_sent = 0

    for event in load_jsonl(jsonl_path):
        batch.append(event)

        if len(batch) >= batch_size:
            response = requests.post(
                f"{api_url}/events/ingest",
                json={"events": batch},
                timeout=30,
            )
            response.raise_for_status()
            total_sent += len(batch)
            print(response.json())
            batch = []

    if batch:
        response = requests.post(
            f"{api_url}/events/ingest",
            json={"events": batch},
            timeout=30,
        )
        response.raise_for_status()
        total_sent += len(batch)
        print(response.json())

    return total_sent


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--events", required=True)
    parser.add_argument("--api-url", default="http://127.0.0.1:8000")
    parser.add_argument("--batch-size", type=int, default=100)
    return parser.parse_args()


def main():
    args = parse_args()
    total = replay_events(args.events, args.api_url, args.batch_size)
    print(f"Sent {total} events")


if __name__ == "__main__":
    main()