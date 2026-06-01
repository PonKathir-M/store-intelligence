import argparse
from datetime import datetime, timedelta
from pathlib import Path

from pipeline.detect import run_detection


VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv"}


def camera_id_for(video_path: Path, index: int) -> str:
    name = video_path.stem.upper()

    if "ENTRY" in name or "DOOR" in name:
        return "CAM_ENTRY_01"

    if "BILL" in name or "CASH" in name or "COUNTER" in name:
        return "CAM_BILLING_01"

    if "MAIN" in name or "FLOOR" in name:
        return "CAM_MAIN_01"

    return f"CAM_{index:02d}"


def find_videos(input_dir: str) -> list[Path]:
    root = Path(input_dir)
    videos = [
        path
        for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() in VIDEO_EXTENSIONS
    ]
    return sorted(videos)


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", required=True)
    parser.add_argument("--output", default="data/events/detected_events.jsonl")
    parser.add_argument("--store-id", default="ST1008")
    parser.add_argument("--start-time", default="2026-04-10T12:00:00+00:00")
    parser.add_argument("--frame-stride", type=int, default=30)
    parser.add_argument("--confidence", type=float, default=0.35)
    parser.add_argument("--reset-output", action="store_true")
    return parser.parse_args()


def main():
    args = parse_args()
    output_path = Path(args.output)

    if args.reset_output:
        output_path.unlink(missing_ok=True)

    videos = find_videos(args.input_dir)
    if not videos:
        raise RuntimeError(f"No videos found in {args.input_dir}")

    start_time = datetime.fromisoformat(args.start_time)
    total_events = 0

    for index, video in enumerate(videos, start=1):
        camera_id = camera_id_for(video, index)
        clip_start_time = start_time + timedelta(minutes=20 * (index - 1))

        print(f"Processing {video} as {camera_id}")

        result = run_detection(
            video_path=str(video),
            output_path=str(output_path),
            store_id=args.store_id,
            camera_id=camera_id,
            start_time=clip_start_time,
            frame_stride=args.frame_stride,
            confidence_threshold=args.confidence,
        )
        total_events += result["events_emitted"]
        print(result)

    print(
        {
            "videos_processed": len(videos),
            "output_path": str(output_path),
            "events_emitted": total_events,
        }
    )


if __name__ == "__main__":
    main()
