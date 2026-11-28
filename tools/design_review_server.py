#!/usr/bin/env python3
"""Loopback-only design review API and static-site server."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import uuid
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlparse

API = "/api/design-review/v1"
UI_STYLES = {"merchant", "midnight"}
ARTWORKS = {"storefront", "mark"}
SCENES = {"shop"}
STAGES = {"turn-menu", "purchase", "settled", "rent"}
MAX_BODY = 16_384
MAX_TEXT = 2_000
REFERENCE_FILES = {
    "turn-menu.png", "purchase.png", "settled.png", "rent.png",
    "shop-art.png", "currency.png",
}
PRIVATE_CAPTURE_FILES = {
    f"{variant}-{stage}.png"
    for variant in ("merchant", "midnight")
    for stage in ("turn-menu", "purchase", "settled", "rent")
}

LOCAL_TRODAIN_FAMILIES = {
    "trodain": ("fortune-street-trodain", re.compile(
        r"materials\.json|obj_(?:(?:mass|bld|mark|sign)_[a-z0-9_]+|build01_0[1-7]|(?:board|price|dice)01|ui_game_039)\.glb|obj_ui_cursor_0[1-48]\.png"
    )),
    "scene": (
        "fortune-street-board-scene", re.compile(r"(?:scene|materials)\.json|model-\d{3}\.glb")
    ),
    "characters": (
        "fortune-street-characters",
        re.compile(r"(?:ch_mii_01|ch_nt_(?:ctr|ddk|dkk)|guest-b-head)\.glb"),
    ),
    "materials": ("fortune-street-materials", re.compile(r"materials\.json")),
    "portraits": (
        "fortune-street-ui-native/portraits", re.compile(r"(?:guest-b|ddk|ctr|dkk)\.png")
    ),
    "shop-names": ("fortune-street-game-art", re.compile(r"shop-names\.json")),
}
LOCAL_TRODAIN_MIME = {".glb": "model/gltf-binary", ".json": "application/json", ".png": "image/png"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, indent=2, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


class ReviewStore:
    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self._lock = threading.Lock()
        self.selection_path = directory / "selection.json"

    def selection(self) -> dict[str, Any]:
        with self._lock:
            if self.selection_path.exists():
                return json.loads(self.selection_path.read_text(encoding="utf-8"))
            value = {
                "version": 1,
                "revision": 0,
                "selectedVariant": "merchant",
                "picks": {"uiStyle": "merchant", "artwork": "storefront"},
                "updatedAt": _now(),
            }
            _atomic_json(self.selection_path, value)
            return value

    def update_selection(self, body: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        with self._lock:
            current = (
                json.loads(self.selection_path.read_text(encoding="utf-8"))
                if self.selection_path.exists()
                else {
                    "version": 1,
                    "revision": 0,
                    "selectedVariant": "merchant",
                    "picks": {"uiStyle": "merchant", "artwork": "storefront"},
                    "updatedAt": _now(),
                }
            )
            if body.get("expectedRevision") != current["revision"]:
                return current, False
            picks = body.get("picks")
            if not isinstance(picks, dict):
                raise ValueError("picks must be an object")
            ui_style, artwork = picks.get("uiStyle"), picks.get("artwork")
            if ui_style not in UI_STYLES or artwork not in ARTWORKS:
                raise ValueError("picks contain an unknown uiStyle or artwork")
            updated = {
                "version": 1,
                "revision": current["revision"] + 1,
                "selectedVariant": ui_style,
                "picks": {"uiStyle": ui_style, "artwork": artwork},
                "updatedAt": _now(),
            }
            _atomic_json(self.selection_path, updated)
            return updated, True

def create_bead(canonical_repo: Path, feedback: dict[str, Any]) -> str:
    pin = feedback.get("pin")
    where = f" at ({pin['x']:.3f}, {pin['y']:.3f})" if pin else ""
    description = (
        f"Scene: {feedback['scene']}\nStage: {feedback['stage']}\n"
        f"UI style: {feedback['variant']}\nArtwork: {feedback['artwork']}\n"
        f"Pin: {where or 'none'}\n\n{feedback['text']}"
    )
    result = subprocess.run(
        [
            "bd", "create", f"Design review: {feedback['scene']} / {feedback['stage']}",
            "--type", "task", "--priority", "2", "--labels", "design-review",
            "--description", description, "--metadata", json.dumps(feedback), "--silent",
        ],
        cwd=canonical_repo,
        capture_output=True,
        text=True,
        timeout=20,
        check=True,
    )
    issue_id = result.stdout.strip().splitlines()[-1] if result.stdout.strip() else ""
    if not issue_id:
        raise RuntimeError("bd create did not return an issue ID")
    subprocess.run(
        ["bd", "backup", "--force"], cwd=canonical_repo, capture_output=True,
        text=True, timeout=30, check=True,
    )
    beads = canonical_repo / ".beads"
    for filename in ("issues.jsonl", "dependencies.jsonl"):
        shutil.copy2(beads / "backup" / filename, beads / filename)
    return issue_id


def list_beads(canonical_repo: Path) -> list[dict[str, Any]]:
    result = subprocess.run(
        ["bd", "list", "--all", "--label", "design-review", "--json"],
        cwd=canonical_repo, capture_output=True,
        text=True, timeout=10, check=True,
    )
    output = result.stdout.strip()
    if not output or output == "No issues found.":
        return []
    value = json.loads(output)
    records: list[dict[str, Any]] = []
    for issue in value if isinstance(value, list) else []:
        metadata = issue.get("metadata", {})
        if isinstance(metadata, str):
            try:
                metadata = json.loads(metadata)
            except json.JSONDecodeError:
                metadata = {}
        if not isinstance(metadata, dict) or metadata.get("requestId") is None:
            continue
        records.append({
            **metadata,
            "id": metadata["requestId"],
            "issueId": issue.get("id", ""),
            "status": issue.get("status", "open"),
        })
    return records


def _validate_feedback(body: dict[str, Any]) -> dict[str, Any]:
    if body.get("scene") not in SCENES or body.get("stage") not in STAGES | {None}:
        raise ValueError("unknown scene or stage")
    if body.get("variant") not in UI_STYLES or body.get("artwork") not in ARTWORKS:
        raise ValueError("unknown variant or artwork")
    text = body.get("text")
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_TEXT:
        raise ValueError(f"text must contain 1 to {MAX_TEXT} characters")
    pin = body.get("pin")
    if pin is not None:
        if not isinstance(pin, dict) or set(pin) != {"x", "y"}:
            raise ValueError("pin must be null or an x/y object")
        if not all(isinstance(pin[k], (int, float)) and 0 <= pin[k] <= 1 for k in ("x", "y")):
            raise ValueError("pin coordinates must be between 0 and 1")
    return {key: body.get(key) for key in ("scene", "stage", "variant", "artwork", "pin", "text")}


class ReviewServer(ThreadingHTTPServer):
    store: ReviewStore
    static_root: Path
    issue_creator: Callable[[dict[str, Any]], str]
    feedback_lister: Callable[[], list[dict[str, Any]]]
    reference_root: Path
    local_trodain_root: Path | None
    private_capture_root: Path


class ReviewHandler(SimpleHTTPRequestHandler):
    server: ReviewServer

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        server = args[2]
        super().__init__(*args, directory=str(server.static_root), **kwargs)

    def _json(self, status: int, value: Any) -> None:
        encoded = json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)

    def _error(self, status: int, code: str, message: str) -> None:
        self._json(status, {"error": {"code": code, "message": message}})

    def _body(self) -> dict[str, Any]:
        if not self.headers.get("Content-Type", "").lower().startswith("application/json"):
            raise ValueError("Content-Type must be application/json")
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as error:
            raise ValueError("invalid Content-Length") from error
        if length <= 0 or length > MAX_BODY:
            raise ValueError(f"body must contain 1 to {MAX_BODY} bytes")
        value = json.loads(self.rfile.read(length))
        if not isinstance(value, dict):
            raise ValueError("body must be a JSON object")
        return value

    def _same_origin(self) -> bool:
        host = self.headers.get("Host", "")
        hostname = host.rsplit(":", 1)[0].strip("[]")
        if hostname not in {"127.0.0.1", "localhost", "::1"}:
            self._error(403, "forbidden_origin", "mutation requests must use loopback")
            return False
        origin = self.headers.get("Origin")
        if origin and origin not in {f"http://{host}", f"https://{host}"}:
            self._error(403, "forbidden_origin", "Origin must match Host")
            return False
        return True

    def _serve_local_trodain(self, route: str) -> None:
        root = self.server.local_trodain_root
        family, _, filename = route.partition("/")
        definition = LOCAL_TRODAIN_FAMILIES.get(family)
        if root is None or definition is None or definition[1].fullmatch(filename) is None:
            self.send_error(404)
            return
        if not self._same_origin():
            return
        directory = (root / definition[0]).resolve()
        source = (directory / filename).resolve()
        if not directory.is_relative_to(root) or source.parent != directory or not source.is_file():
            self.send_error(404)
            return
        with source.open("rb") as stream:
            self.send_response(200)
            self.send_header("Content-Type", LOCAL_TRODAIN_MIME[Path(filename).suffix])
            self.send_header("Content-Length", str(source.stat().st_size))
            self.send_header("Cache-Control", "private, max-age=3600")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.copyfile(stream, self.wfile)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path.startswith("/review-captures-private/"):
            filename = parsed.path.removeprefix("/review-captures-private/")
            if self.server.local_trodain_root is None or filename not in PRIVATE_CAPTURE_FILES:
                self.send_error(404)
                return
            source = self.server.private_capture_root / filename
            if not source.is_file():
                self.send_error(404)
                return
            content = source.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(content)
        elif parsed.path.startswith("/reference/"):
            filename = parsed.path.removeprefix("/reference/")
            if filename not in REFERENCE_FILES:
                self.send_error(404)
                return
            source = self.server.reference_root / filename
            if not source.is_file():
                self.send_error(404)
                return
            content = source.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(content)
        elif parsed.path == f"{API}/health":
            self._json(200, {
                "status": "ok", "version": 1,
                "reviewBackdrop": (
                    "original-wii" if self.server.local_trodain_root else "project"
                ),
            })
        elif parsed.path == f"{API}/environment":
            original = self.server.local_trodain_root is not None
            self._json(200, {
                "version": 1,
                "backdrop": "original-wii" if original else "project",
                "label": (
                    "Original Wii board · project shop and UI"
                    if original else "Project board · project shop and UI"
                ),
                "privateCaptureBaseUrl": "/review-captures-private" if original else None,
            })
        elif parsed.path == f"{API}/catalog":
            self._json(200, {
                "version": 1,
                "scenes": [{"id": "shop", "label": "Shop", "stages": [
                    {"id": "turn-menu", "label": "Turn menu"},
                    {"id": "purchase", "label": "Purchase"},
                    {"id": "settled", "label": "Settled"},
                    {"id": "rent", "label": "Rent payment"},
                ]}],
                "uiStyles": [{"id": value, "label": value.title()} for value in sorted(UI_STYLES)],
                "artworks": [{"id": value, "label": value.title()} for value in sorted(ARTWORKS)],
                "feedbackStatuses": ["open", "in_progress", "closed"],
            })
        elif parsed.path == f"{API}/selection":
            self._json(200, self.server.store.selection())
        elif parsed.path == f"{API}/feedback":
            query = parse_qs(parsed.query)
            try:
                limit = min(200, max(1, int(query.get("limit", ["100"])[0])))
            except ValueError:
                return self._error(400, "invalid_query", "limit must be an integer")
            try:
                records = self.server.feedback_lister()
            except (
                OSError, RuntimeError, subprocess.SubprocessError, json.JSONDecodeError,
            ) as error:
                return self._error(503, "issue_tracker_unavailable", str(error))
            for key in ("scene", "stage"):
                if key in query:
                    records = [record for record in records if record[key] == query[key][0]]
            self._json(200, {"version": 1, "feedback": records[-limit:]})
        elif parsed.path.startswith("/local-trodain/"):
            self._serve_local_trodain(parsed.path.removeprefix("/local-trodain/"))
        elif parsed.path == "/review-scene":
            self.path = "/index.html"
            super().do_GET()
        elif parsed.path in {"/review", "/review/"}:
            self.path = "/review.html"
            super().do_GET()
        elif parsed.path.startswith("/game"):
            self.path = "/index.html"
            super().do_GET()
        else:
            super().do_GET()

    def do_PUT(self) -> None:  # noqa: N802
        if not self._same_origin():
            return
        if urlparse(self.path).path != f"{API}/selection":
            return self._error(404, "not_found", "unknown API path")
        try:
            state, updated = self.server.store.update_selection(self._body())
        except (ValueError, json.JSONDecodeError) as error:
            return self._error(400, "invalid_request", str(error))
        if not updated:
            return self._json(409, {
                "error": {"code": "revision_conflict", "message": "selection changed"},
                "state": state,
            })
        self._json(200, state)

    def do_POST(self) -> None:  # noqa: N802
        if not self._same_origin():
            return
        if urlparse(self.path).path != f"{API}/feedback":
            return self._error(404, "not_found", "unknown API path")
        try:
            feedback = _validate_feedback(self._body())
            record = {
                "requestId": str(uuid.uuid4()), "createdAt": _now(), **feedback,
            }
            issue_id = self.server.issue_creator(record)
        except (ValueError, json.JSONDecodeError) as error:
            return self._error(400, "invalid_request", str(error))
        except (OSError, RuntimeError, subprocess.SubprocessError) as error:
            return self._error(503, "issue_tracker_unavailable", str(error))
        self._json(HTTPStatus.CREATED, {
            **record, "id": record["requestId"], "issueId": issue_id, "status": "open",
        })


def make_server(host: str, port: int, static_root: Path, state_dir: Path,
                issue_creator: Callable[[dict[str, Any]], str],
                feedback_lister: Callable[[], list[dict[str, Any]]] = lambda: [],
                reference_root: Path | None = None, *,
                local_trodain_root: Path | None = None,
                private_capture_root: Path | None = None) -> ReviewServer:
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("design review server may only bind to loopback")
    server = ReviewServer((host, port), ReviewHandler)
    server.store = ReviewStore(state_dir)
    server.static_root = static_root.resolve()
    server.issue_creator = issue_creator
    server.feedback_lister = feedback_lister
    server.reference_root = (reference_root or state_dir / "reference-media").resolve()
    server.local_trodain_root = local_trodain_root.resolve() if local_trodain_root else None
    server.private_capture_root = (
        private_capture_root or state_dir / "private-captures"
    ).resolve()
    return server


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=15227, type=int)
    parser.add_argument("--static-root", type=Path, default=Path("web/dist"))
    parser.add_argument("--state-dir", type=Path, default=Path(".runtime/design-review"))
    parser.add_argument(
        "--reference-root", type=Path,
        default=Path(".runtime/design-review/reference-media"),
    )
    parser.add_argument(
        "--local-trodain-root", type=Path,
        help="Local runtime root with converted Trodain 3D assets.",
    )
    parser.add_argument(
        "--private-capture-root", type=Path,
        default=Path(".runtime/design-review/private-captures"),
    )
    parser.add_argument("--canonical-repo", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    if not (args.static_root / "index.html").is_file():
        parser.error(f"built frontend is missing: {args.static_root / 'index.html'}")
    server = make_server(
        args.host, args.port, args.static_root, args.state_dir,
        lambda feedback: create_bead(args.canonical_repo.resolve(), feedback),
        lambda: list_beads(args.canonical_repo.resolve()),
        args.reference_root,
        local_trodain_root=args.local_trodain_root,
        private_capture_root=args.private_capture_root,
    )
    print(f"Design review ready at http://{args.host}:{args.port}/review/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
