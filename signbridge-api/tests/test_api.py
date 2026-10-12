from .conftest import ADMIN, concept_body


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_empty_manifest(client):
    m = client.get("/v1/manifest").json()
    assert m["vocabularyVersion"] == 0
    assert m["modelVersion"] == 0
    assert m["assets"] == []


def test_admin_requires_key(client):
    assert client.get("/v1/admin/concepts").status_code == 401
    assert client.get("/v1/admin/concepts", headers={"X-Admin-Key": "nope"}).status_code == 401
    assert client.get("/v1/admin/concepts", headers=ADMIN).status_code == 200


def test_admin_disabled_without_key(client, monkeypatch):
    monkeypatch.setenv("ADMIN_API_KEY", "")
    assert client.get("/v1/admin/concepts", headers=ADMIN).status_code == 503


def test_draft_hidden_then_approved_visible(client):
    r = client.post("/v1/admin/concepts", json=concept_body(), headers=ADMIN)
    assert r.status_code == 200
    v = client.get("/v1/vocabulary").json()
    assert v["concepts"] == []

    client.post("/v1/admin/concepts/water/status", json={"status": "approved"}, headers=ADMIN)
    v = client.get("/v1/vocabulary").json()
    assert [c["id"] for c in v["concepts"]] == ["water"]
    assert v["version"] >= 2
    assert client.get("/v1/manifest").json()["vocabularyVersion"] == v["version"]


def test_since_filter(client):
    client.post("/v1/admin/concepts", json=concept_body("water", "approved"), headers=ADMIN)
    v1 = client.get("/v1/vocabulary").json()["version"]
    client.post("/v1/admin/concepts", json=concept_body("tea", "approved"), headers=ADMIN)
    v = client.get(f"/v1/vocabulary?since={v1}").json()
    assert [c["id"] for c in v["concepts"]] == ["tea"]
    assert client.get(f"/v1/vocabulary?since={v['version']}").json()["concepts"] == []


def test_retired_goes_to_removed_ids(client):
    client.post("/v1/admin/concepts", json=concept_body("water", "approved"), headers=ADMIN)
    v1 = client.get("/v1/vocabulary").json()["version"]
    client.post("/v1/admin/concepts/water/status", json={"status": "retired"}, headers=ADMIN)
    v = client.get(f"/v1/vocabulary?since={v1}").json()
    assert v["concepts"] == []
    assert v["removedIds"] == ["water"]


def test_concept_validation(client):
    bad = concept_body("Bad Id!")
    assert client.post("/v1/admin/concepts", json=bad, headers=ADMIN).status_code == 422
    missing = concept_body()
    del missing["labels"]["ta"]
    assert client.post("/v1/admin/concepts", json=missing, headers=ADMIN).status_code == 422


def test_asset_upload_and_manifest(client):
    client.post("/v1/admin/concepts", json=concept_body("water", "approved"), headers=ADMIN)
    data = b"fake-mp4-bytes"
    r = client.post(
        "/v1/admin/concepts/water/asset",
        files={"file": ("../../evil.mp4", data, "video/mp4")},
        headers=ADMIN,
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["filename"].startswith("water_") and "/" not in body["filename"]
    assert len(body["sha256"]) == 64

    m = client.get("/v1/manifest").json()
    assert len(m["assets"]) == 1
    asset = m["assets"][0]
    assert asset["conceptId"] == "water" and asset["sha256"] == body["sha256"]
    path = "/files/" + body["filename"]
    assert asset["url"].endswith(path)
    assert client.get(path).content == data


def test_asset_rejects_bad_type_and_unknown_concept(client):
    client.post("/v1/admin/concepts", json=concept_body("water"), headers=ADMIN)
    r = client.post("/v1/admin/concepts/water/asset", files={"file": ("a.exe", b"x")}, headers=ADMIN)
    assert r.status_code == 400
    r = client.post("/v1/admin/concepts/nope/asset", files={"file": ("a.mp4", b"x")}, headers=ADMIN)
    assert r.status_code == 404


def test_feedback(client):
    ok = client.post("/v1/feedback", json={"predictedId": "water", "correctedId": "tea", "confidence": 0.4})
    assert ok.status_code == 201
    bad = client.post("/v1/feedback", json={"predictedId": "water", "correctedId": "tea", "confidence": 3})
    assert bad.status_code == 422
    rows = client.get("/v1/admin/feedback", headers=ADMIN).json()
    assert len(rows) == 1 and rows[0]["correctedId"] == "tea"


def test_model_upload_creates_release(client):
    r = client.post("/v1/admin/model", files={"file": ("m.tflite", b"model-bytes")}, headers=ADMIN)
    assert r.status_code == 200, r.text
    m = client.get("/v1/manifest").json()
    assert m["modelVersion"] == 1
    assert m["model"]["sha256"] == r.json()["sha256"]
    assert client.post("/v1/admin/model", files={"file": ("m.txt", b"x")}, headers=ADMIN).status_code == 400
