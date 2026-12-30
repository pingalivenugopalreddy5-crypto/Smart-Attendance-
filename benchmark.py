"""Model timing only. Does not read the roster, start attendance, or retain images."""

import argparse
import time
import json
import platform
import cv2
import numpy as np
from vision import Vision


def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "--source", help="0 for a webcam or path to an authorized local recording"
    )
    p.add_argument("--frames", type=int, default=60)
    p.add_argument("--detail", action="store_true")
    args = p.parse_args()
    if not 5 <= args.frames <= 2000:
        p.error("Use 5 to 2000 frames")
    mode = "synthetic"
    cap = None
    if args.source:
        mode = "camera" if args.source.isdigit() else "file"
        cap = cv2.VideoCapture(int(args.source) if mode == "camera" else args.source)
        if not cap.isOpened():
            raise SystemExit("Cannot open source")
    ai = Vision()
    image = np.random.default_rng(41).integers(0, 255, (720, 1280, 3), dtype=np.uint8)
    synthetic = np.array(
        [180, 120, 150, 160, 220, 175, 290, 175, 255, 205, 223, 240, 291, 240, 0.98],
        np.float32,
    )
    times = []
    counts = []
    crops = []
    for _ in range(args.frames + 4):
        if cap is not None:
            ok, image = cap.read()
            if not ok:
                break
        start = time.perf_counter()
        faces = ai.detect(image, 1152 if args.detail else 768)
        work = (
            [synthetic]
            if cap is None
            else [f for f in faces if not ai.quality(image, f)][:4]
        )
        for face in work:
            ai.embed(image, face)
            ai.passive(image, face)
        times.append(1000 * (time.perf_counter() - start))
        counts.append(len(faces))
        crops.append(len(work))
    if cap is not None:
        cap.release()
    if len(times) < 5:
        raise SystemExit("Need at least five frames")
    a = np.array(times[4:])
    print(
        json.dumps(
            dict(
                source=mode,
                platform=platform.system(),
                opencv=cv2.__version__,
                detail=args.detail,
                frames=len(a),
                mean_faces=round(float(np.mean(counts[4:])), 2),
                mean_crops=round(float(np.mean(crops[4:])), 2),
                mean_ms=round(float(a.mean()), 2),
                p50_ms=round(float(np.median(a)), 2),
                p95_ms=round(float(np.percentile(a, 95)), 2),
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
