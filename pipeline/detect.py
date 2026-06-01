import argparse
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import cv2
from ultralytics import YOLO

from pipeline.emit import append_jsonl, iso_timestamp, make_event


PERSON_CLASS_ID = 0


def centroid(box):
    x1, y1, x2, y2 = box
    return int((x1 + x2) / 2), int((y1 + y2) / 2)


def simple_zone(frame_width: int, frame_height: int, point: tuple[int, int]) -> str:
    x, y = point

    if y > frame_height * 0.72:
        return "BILLING"

    if x < frame_width / 3:
        return "SKINCARE"

    if x < (frame_width * 2) / 3:
        return "MAKEUP"

    return "HAIRCARE"


def run_detection(
    video_path: str,
    output_path: str,
    store_id: str,
    camera_id: str,
    start_time: datetime,
    frame_stride: int,
    confidence_threshold: float,
):
    model = YOLO("yolov8n.pt")

    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        raise RuntimeError(f"Could not open video: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 15
    frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 1920)
    frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 1080)

    seen_visitors = set()
    visitor_seq = defaultdict(int)

    frame_index = 0
    emitted = 0

    while True:
        ok, frame = cap.read()
        if not ok:
            break

        if frame_index % frame_stride != 0:
            frame_index += 1
            continue

        results = model(frame, verbose=False)[0]

        for detection_index, box in enumerate(results.boxes):
            class_id = int(box.cls[0])
            confidence = float(box.conf[0])

            if class_id != PERSON_CLASS_ID:
                continue

            if confidence < confidence_threshold:
                continue

            xyxy = box.xyxy[0].tolist()
            point = centroid(xyxy)
            zone_id = simple_zone(frame_width, frame_height, point)

            visitor_id = f"VIS_{detection_index + 1:03d}"

            timestamp = iso_timestamp(start_time, frame_index, fps)

            if visitor_id not in seen_visitors:
                seen_visitors.add(visitor_id)
                visitor_seq[visitor_id] += 1

                entry_event = make_event(
                    store_id=store_id,
                    camera_id=camera_id,
                    visitor_id=visitor_id,
                    event_type="ENTRY",
                    timestamp=timestamp,
                    zone_id=None,
                    dwell_ms=0,
                    confidence=confidence,
                    session_seq=visitor_seq[visitor_id],
                )
                append_jsonl(output_path, entry_event)
                emitted += 1

            visitor_seq[visitor_id] += 1

            dwell_event = make_event(
                store_id=store_id,
                camera_id=camera_id,
                visitor_id=visitor_id,
                event_type="ZONE_DWELL",
                timestamp=timestamp,
                zone_id=zone_id,
                dwell_ms=30000,
                confidence=confidence,
                queue_depth=1 if zone_id == "BILLING" else None,
                sku_zone=zone_id,
                session_seq=visitor_seq[visitor_id],
            )
            append_jsonl(output_path, dwell_event)
            emitted += 1

        frame_index += 1

    cap.release()

    return {
        "video_path": video_path,
        "output_path": output_path,
        "events_emitted": emitted,
    }


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", required=True)
    parser.add_argument("--output", default="data/events/detected_events.jsonl")
    parser.add_argument("--store-id", default="ST1008")
    parser.add_argument("--camera-id", default="CAM_MAIN_01")
    parser.add_argument("--start-time", default="2026-04-10T12:00:00+00:00")
    parser.add_argument("--frame-stride", type=int, default=30)
    parser.add_argument("--confidence", type=float, default=0.35)
    parser.add_argument("--reset-output", action="store_true")
    return parser.parse_args()


def main():
    args = parse_args()
    if args.reset_output:
        Path(args.output).unlink(missing_ok=True)
    start_time = datetime.fromisoformat(args.start_time)

    result = run_detection(
        video_path=args.video,
        output_path=args.output,
        store_id=args.store_id,
        camera_id=args.camera_id,
        start_time=start_time,
        frame_stride=args.frame_stride,
        confidence_threshold=args.confidence,
    )

    print(result)


if __name__ == "__main__":
    main()