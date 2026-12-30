"""CPU inference. No camera images are written to disk."""

from pathlib import Path
import time
import cv2
import numpy as np
import onnxruntime as ort

MODELS = Path(__file__).resolve().parent / "models"
cv2.setNumThreads(2)


def unit(x):
    return x / max(float(np.linalg.norm(x)), 1e-8)


def match(vec, roster):
    scores = sorted(((float(vec @ v), k) for k, v in roster.items()), reverse=True)
    if not scores or scores[0][0] < 0.50:
        return None, "Unknown"
    if len(scores) > 1 and scores[0][0] - scores[1][0] < 0.09:
        return None, "Ambiguous"
    return scores[0][1], ""


class Consensus:
    """Accept distinct, recent observations of the same identity at a consistent position."""

    def __init__(self):
        self.rows = {}

    def observe(self, key, box, now):
        x, y, w, h = box
        centre = np.array([x + w / 2, y + h / 2])
        prev = self.rows.get(key)
        n, start = 1, now
        if (
            prev
            and 0 <= now - prev[0] <= 3
            and np.linalg.norm(centre - prev[1]) < max(w, h) * 0.8
        ):
            if now - prev[0] < 0.12:
                return False
            n, start = prev[2] + 1, prev[3]
        self.rows[key] = (now, centre, n, start)
        return n >= 3 and now - start >= 0.55


class Vision:
    def __init__(self):
        self.det = cv2.FaceDetectorYN.create(
            str(MODELS / "yunet.onnx"), "", (640, 384), 0.82, 0.3, 1500
        )
        self.rec = cv2.FaceRecognizerSF.create(str(MODELS / "sface.onnx"), "")
        opt = ort.SessionOptions()
        opt.intra_op_num_threads = 1
        opt.inter_op_num_threads = 1
        self.pad = ort.InferenceSession(
            str(MODELS / "minifas.onnx"), opt, providers=["CPUExecutionProvider"]
        )
        self.cursor = 0
        self.budget = 4

    def detect(self, image, width=768):
        h, w = image.shape[:2]
        s = min(1, width / w, 800 / h)
        a, b = round(w * s), round(h * s)
        small = cv2.resize(image, (a, b))
        padded = cv2.copyMakeBorder(small, 0, -b % 32, 0, -a % 32, cv2.BORDER_CONSTANT)
        self.det.setInputSize(padded.shape[1::-1])
        faces = self.det.detect(padded)[1]
        if faces is None:
            return []
        faces[:, :14] /= s
        return sorted(faces, key=lambda f: f[0])

    def quality(self, img, f, minimum=60):
        x, y, w, h = map(int, f[:4])
        if min(w, h) < minimum:
            return "Move closer"
        if x < 0 or y < 0 or x + w > img.shape[1] or y + h > img.shape[0]:
            return "Partial face"
        patch = cv2.cvtColor(
            cv2.resize(img[y : y + h, x : x + w], (96, 96)), cv2.COLOR_BGR2GRAY
        )
        if not 35 < patch.mean() < 225:
            return "Check lighting"
        if cv2.Laplacian(patch, cv2.CV_32F).var() < 32:
            return "Blurred"
        return ""

    def embed(self, img, f):
        crop = self.rec.alignCrop(img, f)
        return unit(self.rec.feature(crop).flatten().copy())

    def passive(self, img, f, webcam=False):
        # Webcam follows upstream ToTensor (raw BGR floats) and live index 1.
        # Keep the pre-existing CCTV suggestion path separate.
        x, y, w, h = f[:4]
        H, W = img.shape[:2]
        scale = min(2.7, W / w, H / h)
        a, b = int(w * scale), int(h * scale)
        i = int(np.clip(x + (w - a) / 2, 0, W - a))
        j = int(np.clip(y + (h - b) / 2, 0, H - b))
        blob = cv2.dnn.blobFromImage(
            img[j : j + b, i : i + a], 1.0 if webcam else 1 / 255, (80, 80)
        )
        logits = self.pad.run(None, {"input": blob})[0].ravel()
        p = np.exp(logits - logits.max())
        return float(p[1 if webcam else 0] / p.sum())

    def scan(self, img, roster, consensus, detail, webcam=False):
        ts = time.monotonic()
        faces = self.detect(img, 1152 if detail else 768)
        H, W = img.shape[:2]
        results = []
        candidates = []
        for f in faces:
            box = [float(v / k) for v, k in zip(f, [W, H, W, H])]
            reason = self.quality(img, f)
            results.append(dict(box=box, label=reason or "Queued"))
            if not reason:
                candidates.append((f, results[-1]))
        checked = []
        size = len(candidates)
        for k in range(min(size, self.budget)):
            f, row = candidates[(self.cursor + k) % size]
            key, reason = match(self.embed(img, f), roster)
            if not key:
                row["label"] = reason
                continue
            ok = (
                self.passive(img, f, True) if webcam else self.passive(img, f)
            ) >= 0.80
            checked.append((key, ok, row))
        self.cursor = (self.cursor + self.budget) % max(1, size)
        suggested = []
        for key, ok, row in checked:
            if sum(t[0] == key for t in checked) > 1 or not ok:
                consensus.rows.pop(key, None)
                row["label"] = "Conflict" if ok else "Liveness uncertain"
            elif consensus.observe(key, row["box"], ts):
                row["label"] = key + " | Review"
                row["roll"] = key
                suggested.append(key)
            else:
                row["label"] = "Checking"
        ms = (time.monotonic() - ts) * 1000
        if ms > 240:
            self.budget = max(1, self.budget - 1)
        elif ms < 130:
            self.budget = min(8, self.budget + 1)
        return results, suggested, round(ms)
