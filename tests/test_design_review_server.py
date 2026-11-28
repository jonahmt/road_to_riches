from __future__ import annotations

import json
import threading
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from tools.design_review_server import API, create_bead, list_beads, make_server


@pytest.fixture
def review_server(tmp_path: Path):
    static = tmp_path / "dist"
    static.mkdir()
    (static / "index.html").write_text("review shell", encoding="utf-8")
    (static / "review.html").write_text("review studio", encoding="utf-8")
    captures = static / "review-captures"
    captures.mkdir()
    (captures / "merchant-storefront.webp").write_bytes(b"project-storefront")
    created: list[dict[str, object]] = []
    references = tmp_path / "references"
    references.mkdir()
    (references / "purchase.png").write_bytes(b"fixture-png")

    def create_issue(feedback: dict[str, object]) -> str:
        created.append(feedback)
        return "road_to_riches-test"

    server = make_server(
        "127.0.0.1", 0, static, tmp_path / "state", create_issue,
        lambda: [{
            **created[0], "id": created[0]["requestId"],
            "issueId": "road_to_riches-test", "status": "in_progress",
        }] if created else [],
        references,
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", created
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def request_json(base: str, path: str, method: str = "GET", body=None):
    data = json.dumps(body).encode() if body is not None else None
    request = Request(base + path, method=method, data=data)
    if data:
        request.add_header("Content-Type", "application/json")
    with urlopen(request) as response:
        return response.status, json.load(response)


def test_selection_is_atomic_persistent_and_revision_guarded(review_server):
    base, _ = review_server
    _, initial = request_json(base, f"{API}/selection")
    assert initial["selectedVariant"] == initial["picks"]["uiStyle"] == "merchant"

    update = {
        "expectedRevision": initial["revision"],
        "picks": {"uiStyle": "midnight", "artwork": "mark"},
    }
    _, selected = request_json(base, f"{API}/selection", "PUT", update)
    assert selected["selectedVariant"] == "midnight"
    assert selected["picks"]["artwork"] == "mark"

    with pytest.raises(HTTPError) as conflict:
        request_json(base, f"{API}/selection", "PUT", update)
    assert conflict.value.code == 409
    _, saved = request_json(base, f"{API}/selection")
    assert saved == selected


def test_feedback_uses_injected_issue_sink_and_reports_status(review_server):
    base, created = review_server
    body = {
        "scene": "shop", "stage": "purchase", "variant": "merchant",
        "artwork": "storefront", "pin": {"x": 0.25, "y": 0.75}, "text": "More contrast",
    }
    status, record = request_json(base, f"{API}/feedback", "POST", body)
    assert status == 201
    assert record["issueId"] == "road_to_riches-test"
    for key, value in body.items():
        assert created[0][key] == value
    assert created[0]["requestId"] == record["id"]

    _, listing = request_json(base, f"{API}/feedback?scene=shop&limit=10")
    assert listing["feedback"][0]["status"] == "in_progress"


def test_rejects_invalid_feedback_and_serves_both_spa_routes(review_server):
    base, created = review_server
    invalid = {
        "scene": "shop", "stage": "purchase", "variant": "merchant",
        "artwork": "storefront", "pin": {"x": 2, "y": 0}, "text": "Bad pin",
    }
    with pytest.raises(HTTPError) as error:
        request_json(base, f"{API}/feedback", "POST", invalid)
    assert error.value.code == 400
    assert not created
    assert urlopen(base + "/review/").read() == b"review studio"
    asset = "/review-captures/merchant-storefront.webp"
    assert urlopen(base + asset).read() == b"project-storefront"
    assert urlopen(base + "/game/").read() == b"review shell"
    assert urlopen(base + "/review-scene?stage=rent").read() == b"review shell"


def test_reference_media_is_strictly_allowlisted(review_server):
    base, _ = review_server
    assert urlopen(base + "/reference/purchase.png").read() == b"fixture-png"
    for path in ("missing.png", "../selection.json", "purchase.jpg"):
        with pytest.raises(HTTPError) as error:
            urlopen(base + "/reference/" + path)
        assert error.value.code == 404


def test_private_captures_require_local_trodain_opt_in(tmp_path: Path):
    static = tmp_path / "dist"
    static.mkdir()
    (static / "index.html").write_text("game", encoding="utf-8")
    private = tmp_path / "private"
    private.mkdir()
    (private / "merchant-rent.png").write_bytes(b"private-png")

    project = make_server(
        "127.0.0.1", 0, static, tmp_path / "project", lambda _: "unused",
        private_capture_root=private,
    )
    thread = threading.Thread(target=project.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{project.server_port}"
        _, environment = request_json(base, f"{API}/environment")
        assert environment["backdrop"] == "project"
        assert environment["privateCaptureBaseUrl"] is None
        with pytest.raises(HTTPError) as error:
            urlopen(base + "/review-captures-private/merchant-rent.png")
        assert error.value.code == 404
    finally:
        project.shutdown()
        project.server_close()
        thread.join()

    local_trodain = tmp_path / "local-trodain"
    local_trodain.mkdir()
    original = make_server(
        "127.0.0.1", 0, static, tmp_path / "original", lambda _: "unused",
        local_trodain_root=local_trodain, private_capture_root=private,
    )
    thread = threading.Thread(target=original.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{original.server_port}"
        _, environment = request_json(base, f"{API}/environment")
        assert environment["label"] == "Original Wii board · project shop and UI"
        assert environment["privateCaptureBaseUrl"] == "/review-captures-private"
        response = urlopen(base + "/review-captures-private/merchant-rent.png")
        assert response.headers["Content-Type"] == "image/png"
        assert response.read() == b"private-png"
        with pytest.raises(HTTPError) as error:
            urlopen(base + "/review-captures-private/not-allowlisted.png")
        assert error.value.code == 404
    finally:
        original.shutdown()
        original.server_close()
        thread.join()


def test_non_loopback_bind_is_rejected(tmp_path: Path):
    with pytest.raises(ValueError, match="loopback"):
        make_server("0.0.0.0", 0, tmp_path, tmp_path, lambda _: "unused")


def test_empty_beads_listing_is_an_empty_feedback_list(monkeypatch, tmp_path: Path):
    class Result:
        stdout = "No issues found.\n"

    monkeypatch.setattr(
        "tools.design_review_server.subprocess.run", lambda *args, **kwargs: Result(),
    )
    assert list_beads(tmp_path) == []


def test_beads_argv_metadata_export_and_status_round_trip(monkeypatch, tmp_path: Path):
    backup = tmp_path / ".beads" / "backup"
    backup.mkdir(parents=True)
    for filename in ("issues.jsonl", "dependencies.jsonl"):
        (backup / filename).write_text("fixture\n", encoding="utf-8")
    calls: list[list[str]] = []

    class Result:
        def __init__(self, stdout: str):
            self.stdout = stdout

    feedback = {
        "requestId": "request-1", "createdAt": "2026-11-27T00:00:00Z",
        "scene": "shop", "stage": "rent", "variant": "midnight", "artwork": "mark",
        "pin": None, "text": "Literal shell text: $(touch nope); `false`",
    }

    def fake_run(argv, **kwargs):
        calls.append(argv)
        if argv[1] == "create":
            assert kwargs.get("cwd") == tmp_path
            assert "--metadata" in argv
            assert json.loads(argv[argv.index("--metadata") + 1]) == feedback
            return Result("road_to_riches-fixture\n")
        if argv[1] == "backup":
            return Result("")
        assert argv[:4] == ["bd", "list", "--all", "--label"]
        return Result(json.dumps([{
            "id": "road_to_riches-fixture", "status": "closed", "metadata": feedback,
        }]))

    monkeypatch.setattr("tools.design_review_server.subprocess.run", fake_run)
    assert create_bead(tmp_path, feedback) == "road_to_riches-fixture"
    assert (tmp_path / ".beads" / "issues.jsonl").read_text() == "fixture\n"
    records = list_beads(tmp_path)
    assert records[0]["status"] == "closed"
    assert records[0]["text"] == feedback["text"]
    assert len(calls) == 3
