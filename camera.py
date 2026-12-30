"""Optional single RTSP feed. The URL is read only from the host environment."""

import os
import threading
import time
import cv2


class Stream:
    def __init__(self):
        self.lock = threading.Lock()
        self.until = 0
        self.latest = None
        self.thread = None

    def read(self):
        with self.lock:
            self.until = time.monotonic() + 6
            if self.thread is None or not self.thread.is_alive():
                self.thread = threading.Thread(target=self.loop, daemon=True)
                self.thread.start()
            return self.latest

    def loop(self):
        while time.monotonic() < self.until:
            cap = None
            try:
                cap = cv2.VideoCapture(
                    os.environ["ROLLCALL_RTSP"],
                    cv2.CAP_FFMPEG,
                    [
                        cv2.CAP_PROP_OPEN_TIMEOUT_MSEC,
                        4000,
                        cv2.CAP_PROP_READ_TIMEOUT_MSEC,
                        3000,
                    ],
                )
                prev = 0
                while cap.isOpened() and time.monotonic() < self.until:
                    ok, img = cap.read()
                    if not ok:
                        break
                    now = time.monotonic()
                    if now - prev < 0.065:
                        continue
                    prev = now
                    if img.shape[1] > 1440:
                        img = cv2.resize(
                            img, (1440, round(1440 * img.shape[0] / img.shape[1]))
                        )
                    ok, jpg = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 88])
                    if ok:
                        with self.lock:
                            self.latest = (time.monotonic_ns(), jpg.tobytes())
            except cv2.error:
                pass
            finally:
                if cap is not None:
                    cap.release()
                with self.lock:
                    self.latest = None
            time.sleep(0.5)
