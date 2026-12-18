#!/usr/bin/env python3
"""Run a private Castle Trodain match and its web client on this machine."""

import os
import signal
import socket
import subprocess
import sys
import time
from contextlib import suppress
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = "127.0.0.1"
SERVER_PORT = 8877
WEB_PORT = 5187


def configured_port(name: str, default: int) -> int:
    raw = os.environ.get(name, str(default))
    if not raw.isascii() or not raw.isdecimal() or len(raw) > 5 or not 1 <= int(raw) <= 65535:
        raise ValueError(f"{name} must be a port between 1 and 65535.")
    return int(raw)


def check_port(port: int) -> None:
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        probe.bind((HOST, port))
        probe.listen()


def run() -> int:
    try:
        server_port = configured_port("RTR_TRODAIN_SERVER_PORT", SERVER_PORT)
        web_port = configured_port("RTR_TRODAIN_WEB_PORT", WEB_PORT)
        if web_port == server_port:
            raise ValueError("Server and web ports must be different.")
    except ValueError as exc:
        print(f"{exc} No services started.", file=sys.stderr)
        return 1

    for port in (server_port, web_port):
        try:
            check_port(port)
        except OSError as exc:
            print(
                f"Cannot use {HOST}:{port} ({exc.strerror}). No services started.", file=sys.stderr
            )
            return 1

    stopping = False

    def request_shutdown(*_args: object) -> None:
        nonlocal stopping
        stopping = True

    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, request_shutdown)

    children: list[subprocess.Popen] = []
    try:
        server = [
            str(ROOT / "venv/bin/python"),
            "-m",
            "road_to_riches",
            "server",
            "--board",
            "boards/conversion_tests/trodain/trodain.json",
            "--host",
            HOST,
            "--port",
            str(server_port),
            "--humans",
            "1",
            "--ai",
            "3",
            "--ai-delay",
            "0.5",
            "--no-reporting",
        ]
        server_env = {**os.environ, "RTR_TRODAIN_SHOP_PRESENTATIONS": "1"}

        def start_server() -> subprocess.Popen:
            return subprocess.Popen(server, cwd=ROOT, env=server_env, start_new_session=True)

        children.append(start_server())
        client = ["pnpm", "dev", "--host", HOST, "--port", str(web_port), "--strictPort"]
        env = {**os.environ, "VITE_GAME_SERVER_URL": f"ws://{HOST}:{server_port}"}
        children.append(subprocess.Popen(client, cwd=ROOT / "web", env=env, start_new_session=True))
        print(
            f"Open http://{HOST}:{web_port}/trodain   •   Ctrl-C to stop both services", flush=True
        )
        while not stopping:
            game, web = children
            if web.poll() is not None:
                return web.returncode
            if game.poll() is not None:
                if game.returncode:
                    return game.returncode
                # The default server exits after game_over. Keep the results page
                # alive while the next server waits for a new human connection.
                print("Match finished. Preparing the next match.", flush=True)
                children[0] = start_server()
            time.sleep(0.2)
        return 0
    except OSError as exc:
        print(f"Unable to start Trodain ({exc})", file=sys.stderr)
        return 1
    finally:
        # Each service owns a separate process group, including the AI or Vite children.
        for child in children:
            with suppress(ProcessLookupError):
                os.killpg(child.pid, signal.SIGTERM)
        for child in children:
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                with suppress(ProcessLookupError):
                    os.killpg(child.pid, signal.SIGKILL)
                child.wait()


if __name__ == "__main__":
    raise SystemExit(run())
