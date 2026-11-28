"""Run the opt-in Closing Bell showcase in isolated local game processes."""

from __future__ import annotations

import argparse
import asyncio
import logging
import os
import signal
import subprocess
import sys
from asyncio import AbstractEventLoop
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from typing import Any
from urllib.parse import urlsplit

from road_to_riches.board.loader import load_board
from road_to_riches.engine.game_loop import GameConfig, GameLog
from road_to_riches.models.game_state import GameState
from road_to_riches.models.player_state import PlayerState
from road_to_riches.models.square_type import SquareType
from road_to_riches.server.server import GameServer
from road_to_riches.server.server_input import WebSocketPlayerInput
from road_to_riches.server.session import GameSession

from .runtime_support import terminate_owned_process, wait_for_tcp

ROOT = Path(__file__).resolve().parents[1]
BOARD_PATH = "boards/conversion_tests/trodain/trodain.json"
HOST = "127.0.0.1"
PORTS = {"mod": 19936, "original": 19937}


def make_scenario(mode: str) -> tuple[GameConfig, GameState]:
    config = GameConfig(board_path=BOARD_PATH, num_players=4)
    board, stocks = load_board(ROOT / BOARD_PATH)
    if mode == "mod":
        bell_square = board.squares[23]
        bell_square.custom_vars["presentation_base_type"] = bell_square.type.value
        bell_square.type = SquareType.CLOSING_BELL
        human_position, human_from = 22, 21
    else:
        human_position, human_from = 6, 7
    # District D's earlier purchase of 99 shares contributed one gold of fluctuation.
    stocks.get_price(3).fluctuation_component = 1
    players = [
        PlayerState(
            player_id=0,
            position=human_position,
            from_square=human_from,
            ready_cash=1200,
            owned_properties=[4, 5, 7],
            owned_stock={3: 99},
        ),
        PlayerState(1, 4, 3, 2000),
        PlayerState(2, 10, 9, 1200),
        PlayerState(3, 18, 15, 1200),
    ]
    for square_id in players[0].owned_properties:
        board.squares[square_id].property_owner = 0
    return config, GameState(board, stocks, players)


class ShowcaseInput(WebSocketPlayerInput):
    """Force each of the first two players' opening rolls once."""

    def __init__(self, loop: AbstractEventLoop, game_id: str) -> None:
        super().__init__(loop, game_id=game_id)
        self.opening_rolls = {0, 1}

    def choose_pre_roll_action(self, state: GameState, player_id: int, log: GameLog) -> str:
        action = super().choose_pre_roll_action(state, player_id, log)
        if player_id in self.opening_rolls and action == "roll":
            self.opening_rolls.remove(player_id)
            return "roll_1"
        return action


class ShowcaseServer(GameServer):
    def _prepare_session(self, session: GameSession) -> None:
        if session.player_input is None:
            assert self._loop is not None
            session.attach_player_input(ShowcaseInput(self._loop, session.session_id))


def run_game(mode: str) -> None:
    os.environ["ROAD_TO_RICHES_SAVE_DIR"] = str(ROOT / ".runtime" / "closing-bell" / "saves" / mode)
    config, state = make_scenario(mode)
    server = ShowcaseServer(
        config,
        num_humans=1,
        num_ai=3,
        saved_state=state,
        reporting_enabled=False,
        shutdown_when_default_finished=False,
    )
    asyncio.run(server.serve(HOST, PORTS[mode]))


class ShowcaseLauncher:
    def __init__(self) -> None:
        self.games: dict[str, subprocess.Popen[bytes]] = {}
        self.lock = Lock()

    def restart(self, mode: str) -> None:
        with self.lock:
            terminate_owned_process(self.games.pop(mode, None))
            environment = os.environ.copy()
            environment["PYTHONPATH"] = str(ROOT / "src")
            process = subprocess.Popen(
                [sys.executable, "-m", "tools.closing_bell", "--game", mode],
                cwd=ROOT,
                env=environment,
                start_new_session=True,
            )
            try:
                wait_for_tcp(HOST, PORTS[mode], process, timeout=5)
            except RuntimeError:
                terminate_owned_process(process)
                raise
            self.games[mode] = process

    def close(self) -> None:
        with self.lock:
            for process in self.games.values():
                terminate_owned_process(process)


class ShowcaseHTTPHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args: Any, launcher: ShowcaseLauncher, **kwargs: Any) -> None:
        self.launcher = launcher
        super().__init__(*args, **kwargs)

    def redirect(self, location: str) -> None:
        self.send_response(303)
        self.send_header("Location", location)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:
        url = urlsplit(self.path)
        if url.path == "/" and not url.query:
            self.redirect("/play/mod")
            return
        mode = url.path.removeprefix("/play/")
        if url.path.startswith("/play/") and mode in PORTS:
            try:
                self.launcher.restart(mode)
            except RuntimeError as exc:
                self.send_error(503, str(exc))
                return
            self.redirect(f"/?closing-bell={mode}")
            return
        super().do_GET()


def stop_on_signal(_number: int, _frame: Any) -> None:
    raise KeyboardInterrupt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", choices=PORTS, help=argparse.SUPPRESS)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    if args.game:
        run_game(args.game)
        return
    directory = ROOT / "web" / "dist"
    if not (directory / "index.html").is_file():
        parser.exit(2, "Build the web client first with `pnpm --dir web build`.\n")
    launcher = ShowcaseLauncher()
    handler = partial(ShowcaseHTTPHandler, launcher=launcher, directory=str(directory))
    signal.signal(signal.SIGTERM, stop_on_signal)
    try:
        with ThreadingHTTPServer((HOST, 15237), handler) as server:
            print(f"Closing Bell is ready at http://{HOST}:15237/", flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        launcher.close()


if __name__ == "__main__":
    main()
