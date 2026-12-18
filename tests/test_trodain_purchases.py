"""Courtyard-only purchase presentations through the existing game pipeline."""

from unittest.mock import Mock, create_autospec

import pytest

from road_to_riches.engine.game_loop import GameConfig, GameLoop, PlayerInput
from road_to_riches.events.game_events import (
    BuyShopEvent,
    ForcedBuyoutEvent,
    PresentationBarrierEvent,
)
from road_to_riches.events.turn_events import InitBuyShopEvent
from road_to_riches.models.board_state import SquareStatus
from road_to_riches.server.server import GameServer
from scripts import play_trodain

BOARD = "boards/conversion_tests/trodain/trodain.json"
FLAG = "RTR_TRODAIN_SHOP_PRESENTATIONS"


def _loop() -> GameLoop:
    return GameLoop(
        GameConfig(board_path=BOARD),
        create_autospec(PlayerInput, instance=True),
        shop_purchase_viewer=0,
    )


def _own(loop: GameLoop, owner: int, *ids: int) -> None:
    for square_id in ids:
        loop.state.board.squares[square_id].property_owner = owner
        loop.state.players[owner].owned_properties.append(square_id)


def _purchase(loop: GameLoop) -> dict:
    barriers = [
        entry.event
        for entry in loop.pipeline.history
        if isinstance(entry.event, PresentationBarrierEvent)
        and entry.event.presentation_type == "shop_purchase"
    ]
    assert len(barriers) == 1
    assert barriers[0].player_id == 0
    return barriers[0].data


def test_first_shop_shows_single_shop_rent_even_without_increase():
    loop = _loop()
    loop._execute_event(BuyShopEvent(player_id=0, square_id=10))
    assert _purchase(loop) == {
        "buyer_id": 0,
        "square_id": 10,
        "district_id": 4,
        "shops": [{"square_id": 10, "old_price": 38, "new_price": 38}],
    }


def test_ai_purchase_orders_other_shops_and_accounts_for_statuses():
    loop = _loop()
    _own(loop, 2, 17, 2, 1, 8)
    squares = loop.state.board.squares
    squares[1].statuses.append(SquareStatus("discount", 25))
    squares[2].statuses.append(SquareStatus("closed"))
    squares[16].statuses.append(SquareStatus("price_hike", 25))
    loop._execute_event(BuyShopEvent(player_id=2, square_id=16))
    # Three to four shops changes the multiplier from 2.5 to 5.
    # Round down the rent before applying temporary percentages, as in PayRentEvent.
    assert _purchase(loop) == {
        "buyer_id": 2,
        "square_id": 16,
        "district_id": 0,
        "shops": [
            {"square_id": 16, "old_price": 40, "new_price": 200},
            {"square_id": 1, "old_price": 61, "new_price": 123},
            {"square_id": 17, "old_price": 172, "new_price": 345},
        ],
    }


def test_forced_buyout_preserves_investment_and_omits_sellers_other_shops():
    loop = _loop()
    _own(loop, 1, 22)
    _own(loop, 3, 18, 21)
    loop.state.board.squares[21].shop_current_value = 270
    loop._execute_event(ForcedBuyoutEvent(buyer_id=1, square_id=21))
    assert _purchase(loop) == {
        "buyer_id": 1,
        "square_id": 21,
        "district_id": 1,
        "shops": [
            {"square_id": 21, "old_price": 54, "new_price": 67},
            {"square_id": 22, "old_price": 9, "new_price": 11},
        ],
    }
    assert loop.state.players[3].owned_properties == [18]


@pytest.mark.parametrize("accepted", [True, False])
def test_declined_or_unaffordable_purchase_does_not_pause(monkeypatch, accepted):
    loop = _loop()
    if accepted:
        loop.state.players[0].ready_cash = 0
    monkeypatch.setattr(loop.input, "choose_buy_shop", Mock(return_value=accepted))
    loop._execute_event(InitBuyShopEvent(player_id=0, square_id=10, cost=210))
    assert loop.pipeline.is_empty
    assert len(loop.pipeline.history) == 1


@pytest.mark.parametrize("enabled", [True, False])
def test_server_sends_post_purchase_state_then_one_human_owned_request(monkeypatch, enabled):
    monkeypatch.setenv(FLAG, "1" if enabled else "0")
    server = GameServer(GameConfig(board_path=BOARD), num_humans=1, num_ai=3)
    server._loop = Mock()
    session = server._default_session
    assert session is not None
    server._prepare_session(session)
    connection = session.player_input
    assert connection is not None
    human, ai = object(), object()
    connection._player_ws.update({0: human, 3: ai})
    messages = []

    def capture(msg):
        messages.append(msg)
        if msg["msg"] == "presentation_request":
            assert msg["player_id"] == 0
            connection.receive_presentation_ack(msg["request_id"], ai, 3)
            assert not connection._presentation_ack_ready.is_set()
            connection.receive_presentation_ack(msg["request_id"], human, 0)
            assert connection._presentation_ack_ready.is_set()

    def run_one_purchase(loop):
        loop._execute_event(BuyShopEvent(player_id=3, square_id=10))

    monkeypatch.setattr(connection, "_broadcast", capture)
    monkeypatch.setattr(GameLoop, "run", run_one_purchase)
    server._run_game(session)
    requests = [msg for msg in messages if msg["msg"] == "presentation_request"]
    assert len(requests) == int(enabled)
    if enabled:
        state, request, resolution = messages[:3]
        assert state["msg"] == "state_sync"
        assert state["state"]["board"]["squares"][10]["property_owner"] == 3
        assert request["type"] == "shop_purchase"
        assert request["data"]["buyer_id"] == 3
        assert resolution["msg"] == "presentation_resolved"
        assert resolution["request_id"] == request["request_id"]


@pytest.mark.parametrize("custom_ports", [False, True])
def test_launcher_configures_client_server_and_rematches(monkeypatch, capsys, custom_ports):
    monkeypatch.delenv(FLAG, raising=False)
    monkeypatch.delenv("RTR_TRODAIN_SERVER_PORT", raising=False)
    monkeypatch.delenv("RTR_TRODAIN_WEB_PORT", raising=False)
    server_port, web_port = 8877, 5187
    if custom_ports:
        server_port, web_port = 18877, 15187
        monkeypatch.setenv("RTR_TRODAIN_SERVER_PORT", str(server_port))
        monkeypatch.setenv("RTR_TRODAIN_WEB_PORT", str(web_port))
    probes = []
    monkeypatch.setattr(play_trodain, "check_port", probes.append)
    monkeypatch.setattr(play_trodain.signal, "signal", Mock())
    monkeypatch.setattr(play_trodain.os, "killpg", Mock())
    monkeypatch.setattr(play_trodain.time, "sleep", Mock())
    game, web, rematch = Mock(returncode=0), Mock(returncode=0), Mock()
    web.poll.side_effect = [None, 0]
    game.poll.return_value = 0
    start = Mock(side_effect=[game, web, rematch])
    monkeypatch.setattr(play_trodain.subprocess, "Popen", start)
    assert play_trodain.run() == 0
    assert probes == [server_port, web_port]
    assert f"http://127.0.0.1:{web_port}/trodain" in capsys.readouterr().out
    first, client, second = start.call_args_list
    assert first.kwargs["env"][FLAG] == second.kwargs["env"][FLAG] == "1"
    assert FLAG not in client.kwargs["env"]
    assert client.kwargs["env"]["VITE_GAME_SERVER_URL"] == f"ws://127.0.0.1:{server_port}"
    for child, port in [(first, server_port), (client, web_port), (second, server_port)]:
        command = child.args[0]
        assert command[command.index("--port") + 1] == str(port)


@pytest.mark.parametrize("bad_port", ["0", "65536", "bad", "5187"])
def test_launcher_rejects_invalid_or_duplicate_ports_before_binding(monkeypatch, capsys, bad_port):
    monkeypatch.setenv("RTR_TRODAIN_SERVER_PORT", bad_port)
    monkeypatch.setenv("RTR_TRODAIN_WEB_PORT", "5187")
    monkeypatch.setattr(play_trodain, "check_port", Mock(side_effect=AssertionError))
    monkeypatch.setattr(play_trodain.subprocess, "Popen", Mock(side_effect=AssertionError))
    assert play_trodain.run() == 1
    assert "No services started." in capsys.readouterr().err
