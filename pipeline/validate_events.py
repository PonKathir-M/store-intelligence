import argparse
import json
from pathlib import Path

from pydantic import ValidationError

from app.models import EventIn


def validate_jsonl(path: str) -> dict:
    valid = 0
    invalid = 0
    errors = []

    with Path(path).open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            line = line.strip()

            if not line:
                continue

            try:
                payload = json.loads(line)
                EventIn.model_validate(payload)
                valid += 1

            except json.JSONDecodeError as exc:
                invalid += 1
                errors.append(
                    {
                        "line": line_number,
                        "reason": f"Invalid JSON: {exc}",
                    }
                )

            except ValidationError as exc:
                invalid += 1
                errors.append(
                    {
                        "line": line_number,
                        "reason": exc.errors(),
                    }
                )

    return {
        "file": path,
        "valid": valid,
        "invalid": invalid,
        "errors": errors[:20],
        "truncated_errors": max(0, len(errors) - 20),
    }


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--events", required=True)
    return parser.parse_args()


def main():
    args = parse_args()
    result = validate_jsonl(args.events)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()