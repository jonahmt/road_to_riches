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


def check_port(port: int) -> None:
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        probe.bind((HOST, port))
        probe.listen()


def run() -> int:
    for port in (SERVER_PORT, WEB_PORT):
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
            str(SERVER_PORT),
            "--humans",
            "1",
            "--ai",
            "3",
            "--ai-delay",
            "0.5",
            "--no-reporting",
        ]
        children.append(subprocess.Popen(server, cwd=ROOT, start_new_session=True))
        client = ["pnpm", "dev", "--host", HOST, "--port", str(WEB_PORT), "--strictPort"]
        env = {**os.environ, "VITE_GAME_SERVER_URL": f"ws://{HOST}:{SERVER_PORT}"}
        children.append(subprocess.Popen(client, cwd=ROOT / "web", env=env, start_new_session=True))
        print(
            f"Open http://{HOST}:{WEB_PORT}/trodain   •   Ctrl-C to stop both services", flush=True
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
                children[0] = subprocess.Popen(server, cwd=ROOT, start_new_session=True)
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
