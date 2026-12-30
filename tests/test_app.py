import io, os, tempfile
from pathlib import Path
import pytest
import cv2
import numpy as np
from openpyxl import load_workbook
from fastapi.testclient import TestClient

# Never use a teacher's live database.
sandbox = tempfile.TemporaryDirectory()
os.environ["ROLLCALL_DATA"] = sandbox.name
import server
from vision import Consensus, Vision, match

img = np.random.default_rng(7).integers(50, 210, (480, 640, 3), dtype=np.uint8)
jpeg = cv2.imencode(".jpg", img)[1].tobytes()
headers = {"Content-Type": "image/jpeg"}
face = np.array(
    [180, 120, 150, 160, 220, 175, 290, 175, 255, 205, 223, 240, 291, 240, 0.98],
    np.float32,
)


@pytest.fixture()
def client():
    server.memory.clear()
    with server.db() as c:
        for t in ("students", "lectures", "marks", "changes"):
            c.execute("DELETE FROM " + t)
    return TestClient(server.app, headers={"Authorization": "Bearer " + server.KEY})


def start(client):
    assert client.post(
        "/api/students", json=dict(roll="R1", name="Test User", cohort="A")
    ).is_success
    return client.post("/api/lectures", json=dict(subject="OS", cohort="A")).json()


def test_auth(client):
    assert TestClient(server.app).get("/api/state").status_code == 401
    assert client.get("/private/register.sqlite3").status_code == 404
    assert client.get("/api/state").status_code == 200


def test_persistence(client):
    i = start(client)
    with TestClient(server.app, headers=client.headers) as new:
        assert new.get("/api/state").json()["marks"][0]["status"] == "Unseen"
        assert new.post(f"/api/finish/{i}").status_code == 400
        assert (
            new.post(
                "/api/lectures", json={"subject": "Lab", "cohort": "A"}
            ).status_code
            == 400
        )
        assert new.put(f"/api/marks/{i}/R1", json={"status": "Present"}).is_success
        assert new.post(f"/api/finish/{i}").is_success
        assert new.put(f"/api/marks/{i}/R1", json={"status": "Late"}).status_code == 400
        assert new.put(
            f"/api/marks/{i}/R1",
            json={"status": "Late", "reason": "arrived during lab"},
        ).is_success
        assert len(new.get("/api/state").json()["changes"]) == 2


@pytest.mark.parametrize("fmt", ["pdf", "xlsx", "csv"])
def test_report(client, fmt):
    i = start(client)
    path = f"/api/export/{i}/{fmt}"
    assert client.get(path).status_code == 400
    client.put(f"/api/marks/{i}/R1", json={"status": "Absent"})
    client.post(f"/api/finish/{i}")
    contents = client.get(path).content
    if fmt == "xlsx":
        assert load_workbook(io.BytesIO(contents)).active["C2"].value == "Absent"
    elif fmt == "pdf":
        assert contents.startswith(b"%PDF") and b"%%EOF" in contents
    else:
        assert b"R1,Test User,Absent" in contents


def test_models():
    ai = Vision()
    assert not ai.detect(img)
    vector = ai.embed(img, face)
    assert vector.shape == (128,) and np.isclose(np.linalg.norm(vector), 1)
    assert 0 <= ai.passive(img, face) <= 1
    assert match(vector, {"a": vector})[0] == "a"
    assert match(vector, {"a": vector, "b": vector})[0] is None
    assert match(vector, {"b": -vector})[0] is None


def test_consent_and_face_deletion(client, monkeypatch):
    start(client)
    endpoint = "/api/enroll/R1"
    assert client.post(endpoint, headers=headers, content=jpeg).status_code == 400
    ai = server.vision()
    assert (
        client.post(
            endpoint + "?consent=true", headers=headers, content=jpeg
        ).status_code
        == 400
    )
    monkeypatch.setattr(ai, "detect", lambda x: [face])
    assert client.post(
        endpoint + "?consent=true", headers=headers, content=jpeg
    ).is_success
    assert client.get("/api/state").json()["students"][0]["enrolled"] == 1
    assert client.delete(endpoint).is_success
    assert client.get("/api/state").json()["students"][0]["enrolled"] == 0


def test_fresh_evidence():
    c = Consensus()
    box = [0.1, 0.1, 0.15, 0.15]
    assert not c.observe("R", box, 1)
    assert not c.observe("R", box, 1.01)
    assert not c.observe("R", box, 1.3)
    assert c.observe("R", box, 1.7)
    assert not c.observe("R", box, 6)
    assert not c.observe("R", [0.8, 0.8, 0.15, 0.15], 6.4)


def test_scan_cannot_overwrite_faculty(client, monkeypatch):
    i = start(client)
    monkeypatch.setattr(server.vision(), "scan", lambda *args: ([], ["R1"], 5))

    def send(seq):
        return client.post(
            f"/api/scan/{i}?seq={seq}&source=test", headers=headers, content=jpeg
        )

    assert send(1).json()["changed"] == 1
    assert send(1).status_code == 409
    assert client.get("/api/state").json()["marks"][0]["status"] == "Review"
    client.put(f"/api/marks/{i}/R1", json={"status": "Excused"})
    assert send(2).json()["changed"] == 0
    assert client.get("/api/state").json()["marks"][0]["status"] == "Excused"
    client.post(f"/api/finish/{i}")
    assert send(3).status_code == 400


def test_uncertain_pad_never_suggests(monkeypatch):
    ai = Vision()
    monkeypatch.setattr(ai, "detect", lambda *args: [face])
    monkeypatch.setattr(ai, "passive", lambda *args: 0.1)
    roster = {"R": ai.embed(img, face)}
    c = Consensus()
    boxes, ids, _ = ai.scan(img, roster, c, False)
    assert boxes[0]["label"] == "Liveness uncertain" and not ids and not c.rows


def begin(client, i, token="first"):
    return client.post(f"/api/webcam/{i}/start?source={token}")


def frame(client, i, seq, token="first"):
    return client.post(
        f"/api/scan/{i}?webcam=true&seq={seq}&source={token}",
        headers=headers,
        content=jpeg,
    )


def test_webcam_automatic_and_restart(client, monkeypatch):
    client.post("/api/students", json=dict(roll="R2", name="Other", cohort="A"))
    i = start(client)

    def marks():
        return {
            r["roll"]: r["status"] for r in client.get("/api/state").json()["marks"]
        }

    assert begin(client, i).is_success
    assert marks() == {"R1": "Absent", "R2": "Absent"}
    ai = server.vision()
    monkeypatch.setattr(ai, "detect", lambda *args: [face])
    monkeypatch.setattr(ai, "passive", lambda *args: 0.93)
    assert client.post(
        "/api/enroll/R1?consent=true", headers=headers, content=jpeg
    ).is_success
    import time

    for seq in (1, 2):
        assert frame(client, i, seq).json()["changed"] == 0
        time.sleep(0.31)
    r = frame(client, i, 3).json()
    assert r["changed"] == 1 and "Present" in r["boxes"][0]["label"]
    assert marks() == {"R1": "Present", "R2": "Absent"}
    assert begin(client, i, "second").is_success
    assert frame(client, i, 4).status_code == 409
    assert marks() == {"R1": "Present", "R2": "Absent"}
    assert len(client.get("/api/state").json()["changes"]) == 3
    assert client.post(f"/api/finish/{i}").is_success
    assert begin(client, i).status_code == 400


@pytest.mark.parametrize("status", ["Absent", "Excused", "Late", "Present"])
def test_webcam_preserves_override(client, monkeypatch, status):
    i = start(client)
    client.put(f"/api/marks/{i}/R1", json={"status": status})
    begin(client, i)
    monkeypatch.setattr(server.vision(), "scan", lambda *args: ([], ["R1"], 5))
    assert frame(client, i, 1).json()["changed"] == 0
    row = client.get("/api/state").json()["marks"][0]
    assert row["status"] == status and row["method"] == "Faculty"


def test_conflict_and_spoof_do_not_mark(client, monkeypatch):
    i = start(client)
    ai = server.vision()
    monkeypatch.setattr(ai, "detect", lambda *args: [face])
    client.post("/api/enroll/R1?consent=true", headers=headers, content=jpeg)
    begin(client, i)
    monkeypatch.setattr(ai, "passive", lambda *args: 0.05)
    assert frame(client, i, 1).json()["boxes"][0]["label"] == "Liveness uncertain"
    monkeypatch.setattr(ai, "passive", lambda *args: 0.97)
    monkeypatch.setattr(ai, "detect", lambda *args: [face, face])
    assert frame(client, i, 2).json()["boxes"][0]["label"] == "Conflict"
    assert client.get("/api/state").json()["marks"][0]["status"] == "Absent"
