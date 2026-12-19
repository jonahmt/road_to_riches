"""Courtyard speed controls only pace local AI actions, never game rules."""

import asyncio
from unittest.mock import AsyncMock, Mock, call

import pytest

from road_to_riches.ai.basic.client import BasicAIClient
from road_to_riches.engine.game_loop import GameConfig
from road_to_riches.protocol import InputRequest, InputRequestType, PresentationRequest, encode
from road_to_riches.server.server import GameServer
from road_to_riches.server.server_input import AIPacing
from road_to_riches.server.session import GameSessionSettings

BOARD = "boards/conversion_tests/trodain/trodain.json"
FLAG = "RTR_TRODAIN_SHOP_PRESENTATIONS"
CHANGE = {"msg": "set_game_speed", "game_id": "default", "player_id": 0, "speed": 1.5}


def _prepare(monkeypatch, humans=1, enabled=True):
    monkeypatch.setenv(FLAG, "1" if enabled else "0")
    server = GameServer(
        GameConfig(board_path=BOARD),
        num_humans=humans,
        num_ai=4 - humans,
        ai_delay=0.5,
        ai_presentation_delay=1.35,
    )
    server._loop = Mock()
    session = server._default_session
    assert session is not None
    server._prepare_session(session)
    assert session.player_input is not None
    return server, session, session.player_input


def test_speed_message_is_scoped_to_the_current_human_socket(monkeypatch):
    server, session, adapter = _prepare(monkeypatch)
    pacing = adapter.ai_pacing
    assert pacing is not None
    speed = Mock()
    monkeypatch.setattr(pacing, "set_speed", speed)
    old, human, ai = AsyncMock(), AsyncMock(), AsyncMock()
    session.register_player(old, 0)
    session.claim_human(human, 0, force=True)
    session.register_player(ai, 1)
    server._set_game_speed(old, CHANGE)
    server._set_game_speed(ai, CHANGE)
    server._set_game_speed(ai, {**CHANGE, "player_id": 1})
    for bad in (0, -1, 3, True, "2", None, [], {}):
        server._set_game_speed(human, {**CHANGE, "speed": bad})
    for invalid in ({"player_id": False}, {"game_id": "other"}, {"game_id": None}):
        server._set_game_speed(human, {**CHANGE, **invalid})
    speed.assert_not_called()
    human.__aiter__.return_value = [encode({**CHANGE, "speed": s}) for s in (1.5, 2, 1)]
    asyncio.run(server._handle_client(human))
    assert speed.call_args_list == [call(1.5), call(2), call(1)]


def test_other_sessions_keep_existing_pacing(monkeypatch):
    for humans, enabled in [(2, True), (1, False)]:
        _, _, adapter = _prepare(monkeypatch, humans, enabled)
        assert adapter.ai_pacing is None
    server, default, _ = _prepare(monkeypatch)
    other = server._sessions.create_session(GameSessionSettings(config=default.config))
    server._prepare_session(other)
    assert other.player_input is not None and other.player_input.ai_pacing is None


@pytest.mark.parametrize("humans,owner,enabled", [(1, 0, True), (1, 1, False), (2, 0, False)])
def test_playback_opt_in_is_local_and_connection_scoped(monkeypatch, humans, owner, enabled):
    server, session, adapter = _prepare(monkeypatch, humans=humans)
    ws = AsyncMock()
    session.register_player(ws, owner)
    server._sessions.bind_connection(ws, session.session_id)

    async def messages():
        yield encode({"msg": "enable_playback", "game_id": session.session_id})
        assert (adapter._playback_ws is ws) is enabled

    ws.__aiter__.side_effect = messages
    asyncio.run(server._handle_client(ws))
    assert adapter._playback_ws is None


def test_in_flight_speed_changes_charge_only_remaining_game_time(monkeypatch):
    pacing = AIPacing(0.5, 1.35)
    now = 0.0
    requested = []
    monkeypatch.setattr("road_to_riches.server.server_input.monotonic", lambda: now)

    def wait(timeout):
        nonlocal now
        requested.append(timeout)
        if len(requested) == 1:
            now += 0.1
            pacing.set_speed(2)
        elif len(requested) == 2:
            now += 0.05
            pacing.set_speed(1.5)
        else:
            now += timeout

    monkeypatch.setattr(pacing._changed, "wait", wait)
    pacing.wait(0.5)
    pacing.wait(1.35)
    pacing.set_speed(1)
    pacing.wait(0.5)
    assert requested == pytest.approx([0.5, 0.2, 0.2, 0.9, 0.5])


def test_local_ai_results_leave_time_for_all_pages(monkeypatch):
    _, session, adapter = _prepare(monkeypatch)
    human, bot = object(), object()
    session.register_player(human, 0)
    session.register_player(bot, 1)
    adapter.enable_playback(human)
    received = []

    def deliver(msg):
        if msg["msg"] == "presentation_request":
            received.append(msg)
            owner = msg["player_id"]
            adapter.receive_presentation_ack(msg["request_id"], session.player_to_ws[owner], owner)

    wait = Mock()
    monkeypatch.setattr(adapter, "_send_state", Mock())
    monkeypatch.setattr(adapter, "_broadcast", deliver)
    monkeypatch.setattr(adapter.ai_pacing, "wait", wait)
    adapter.present(Mock(), PresentationRequest("human", "promotion_completed", 0))
    assert received[0]["data"] == {}
    wait.assert_not_called()

    for name, duration in (
        ("promotion_completed", 4.2),
        ("stock_trade", 2.0),
        ("stock_price_changed", 2.6),
        ("rent_payment", 2.2),
        ("venture_card_revealed", 2.8),
        ("arcade_intro", 2.0),
        ("arcade_result", 4.0),
    ):
        adapter.present(Mock(), PresentationRequest(name, name, 1))
        wait.assert_called_once_with(duration)
        wait.reset_mock()
    assert received[1]["data"] == {"intro_ms": 1700, "stop_ms": 2500}


def test_ai_waits_once_after_prompt_and_ack_including_disconnect(monkeypatch):
    server, session, adapter = _prepare(monkeypatch)
    pacing = adapter.ai_pacing
    assert pacing is not None
    spawn = Mock()
    monkeypatch.setattr("road_to_riches.server.server.subprocess.Popen", spawn)
    server._spawn_ai_clients(session, "localhost", 8877)
    cmd = spawn.call_args.args[0]
    ai = BasicAIClient(
        player_id=1,
        delay=float(cmd[cmd.index("--delay") + 1]),
        presentation_delay=float(cmd[cmd.index("--presentation-delay") + 1]),
    )
    sleep = Mock()
    monkeypatch.setattr("road_to_riches.ai.basic.client.time.sleep", sleep)
    human, bot = object(), object()
    session.register_player(human, 0)
    session.register_player(bot, 1)
    timeline = []
    purchase = {"intro_ms": 1650, "stop_ms": 2550, "shops": [{}, {}]}

    def deliver(msg):
        timeline.append(msg["msg"])
        if msg["msg"] == "input_request":
            owner = msg["player_id"]
            assert adapter.receive_response(42, session.player_to_ws[owner], owner)
        elif msg["msg"] == "presentation_request":
            owner = msg["player_id"]
            if owner == 1:
                assert ai.presentation_ack_message("id", owner, purchase=msg["data"])
            adapter.receive_presentation_ack("id", session.player_to_ws[owner], owner)

    def wait(seconds):
        timeline.append(seconds)
        if seconds == 6.75:
            session.remove_connection(human)

    monkeypatch.setattr(adapter, "_send_state", Mock())
    monkeypatch.setattr(adapter, "_broadcast", deliver)
    monkeypatch.setattr(pacing, "wait", wait)
    for owner in (0, 1):
        request = InputRequest(InputRequestType.CHOOSE_PATH, owner, {"choices": []})
        if owner == 1:
            assert ai.response_message(request) is not None
        assert adapter._request_input(request, Mock()) == 42
        adapter.present(Mock(), PresentationRequest("id", "rent_payment", owner))
    adapter.present(Mock(), PresentationRequest("id", "shop_purchase", 1, purchase))
    sleep.assert_not_called()
    assert timeline == [
        "input_request",
        "presentation_request",
        "presentation_resolved",
        "input_request",
        0.5,
        "presentation_request",
        1.35,
        "presentation_resolved",
        "presentation_request",
        6.75,
        "presentation_resolved",
    ]
