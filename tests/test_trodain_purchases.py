"""Courtyard-only purchase presentations through the existing game pipeline."""

from unittest.mock import Mock, create_autospec

import pytest

from road_to_riches.ai.basic.client import BasicAIClient
from road_to_riches.engine.game_loop import GameConfig, GameLoop, PlayerInput
from road_to_riches.events.game_events import (
    BuyShopEvent,
    ForcedBuyoutEvent,
    InvestInShopEvent,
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
        shop_purchase_presentations=True,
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
    assert barriers[0].player_id == barriers[0].data["buyer_id"]
    return barriers[0].data


def _stop(square_id, before, after, old_capital, new_capital):
    return {
        "square_id": square_id,
        "old_price": before,
        "new_price": after,
        "old_max_capital": old_capital,
        "new_max_capital": new_capital,
    }


def test_first_shop_shows_single_shop_rent_even_without_increase():
    loop = _loop()
    loop._execute_event(BuyShopEvent(player_id=0, square_id=10))
    assert _purchase(loop) == {
        "buyer_id": 0,
        "square_id": 10,
        "district_id": 4,
        "owned_count": 1,
        "district_total": 4,
        "intro_ms": 0,
        "stop_ms": 850,
        "shops": [_stop(10, 38, 38, 105, 105)],
    }


@pytest.mark.parametrize("investor", [0, 2])
@pytest.mark.parametrize("enabled", [True, False])
def test_investment_before_market_receipt(monkeypatch, investor, enabled):
    monkeypatch.setenv(FLAG, "1" if enabled else "0")
    server = GameServer(GameConfig(board_path=BOARD), num_humans=1, num_ai=3)
    server._loop = Mock()
    session = server._default_session
    assert session is not None
    server._prepare_session(session)
    adapter = session.player_input
    assert adapter is not None
    socket = object()
    adapter.set_client_for_player(investor, socket)
    timeline = []
    if adapter.ai_pacing:
        monkeypatch.setattr(adapter.ai_pacing, "wait", timeline.append)

    def capture(msg):
        if msg["msg"] == "presentation_request":
            timeline.append(msg["type"])
            assert msg["player_id"] == investor
            if msg["type"] == "shop_investment":
                assert msg["data"] == {
                    "player_id": investor,
                    "square_id": 1,
                    "amount": 60,
                    "old_value": 190,
                    "new_value": 250,
                    "old_price": 33,
                    "new_price": 53,
                    "old_max_capital": 95,
                    "new_max_capital": 35,
                    "intro_ms": 2000,
                    "stop_ms": 2000,
                }
            else:
                assert msg["data"]["cause_event"] == "InvestInShopEvent"
                assert msg["data"]["old_price"] == 12
                assert msg["data"]["new_price"] == 13
            adapter.receive_presentation_ack(msg["request_id"], socket, investor)
        elif msg["msg"] == "presentation_resolved":
            timeline.append("resolved")

    def run_investment(loop):
        _own(loop, investor, 1)
        loop._execute_event(InvestInShopEvent(player_id=investor, square_id=1, amount=60))

    monkeypatch.setattr(adapter, "_broadcast", capture)
    monkeypatch.setattr(GameLoop, "run", run_investment)
    server._run_game(session)
    expected = []
    if enabled:
        expected.append("shop_investment")
        if investor:
            expected.append(4.0)
        expected.append("resolved")
    expected.append("stock_price_changed")
    if enabled and investor:
        expected.append(session.ai_presentation_delay)
    expected.append("resolved")
    assert timeline == expected


def test_investment_reports_real_amount_and_rent_even_without_market_change():
    game = _loop()
    _own(game, 0, 1)
    game.state.players[0].ready_cash = 1
    game.state.board.squares[1].statuses.append(SquareStatus("discount", 25))
    game._execute_event(InvestInShopEvent(player_id=0, square_id=1, amount=50))
    # No remaining funds means a second attempt cannot generate another receipt.
    game._execute_event(InvestInShopEvent(player_id=0, square_id=1, amount=50))
    game.input.present.assert_called_once()
    request = game.input.present.call_args.args[1]
    assert request.presentation_type == "shop_investment"
    assert request.data["amount"] == 1
    assert request.data["new_value"] == 191
    assert request.data["new_max_capital"] == 94
    assert request.data["old_price"] == request.data["new_price"] == 24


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
        "owned_count": 4,
        "district_total": 4,
        "intro_ms": 1650,
        "stop_ms": 2550,
        "shops": [
            _stop(1, 61, 123, 570, 1710),
            # The closed shop gains investment capacity despite zero rent.
            _stop(2, 0, 0, 1410, 4230),
            _stop(17, 172, 345, 1080, 3240),
            _stop(16, 40, 200, 100, 1800),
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
        "owned_count": 2,
        "district_total": 4,
        "intro_ms": 1650,
        "stop_ms": 2550,
        "shops": [
            _stop(22, 9, 11, 45, 90),
            _stop(21, 54, 67, 0, 90),
        ],
    }
    assert loop.state.players[3].owned_properties == [18]


def test_unchanged_shops_count_toward_district_ownership_without_a_stop():
    loop = _loop()
    _own(loop, 0, 1, 2)
    closed = loop.state.board.squares[2]
    closed.statuses.append(SquareStatus("closed"))
    closed.shop_current_value = 1880
    loop._execute_event(BuyShopEvent(player_id=0, square_id=16))
    data = _purchase(loop)
    assert data["owned_count"] == 3
    assert [stop["square_id"] for stop in data["shops"]] == [1, 16]


@pytest.mark.parametrize("owned", [(), (1,), (1, 2, 17)])
def test_ai_buyers_wait_for_every_stop_before_acknowledging(monkeypatch, owned):
    sleep = Mock()
    monkeypatch.setattr("road_to_riches.ai.basic.client.time.sleep", sleep)
    loop = _loop()
    _own(loop, 2, *owned)
    loop._execute_event(BuyShopEvent(player_id=2, square_id=16))
    data = _purchase(loop)
    ai = BasicAIClient(player_id=2)
    assert ai.presentation_ack_message("purchase", 0, purchase=data) is None
    sleep.assert_not_called()
    ack = ai.presentation_ack_message("purchase", 2, purchase=data)
    sleep.assert_called_once_with((1650 + 2550 * (len(owned) + 1)) / 1000 if owned else 0.85)
    assert ack is not None and ack["request_id"] == "purchase"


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
@pytest.mark.parametrize("buyer", [0, 3])
def test_server_only_accepts_the_buyers_ack(monkeypatch, enabled, buyer):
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
            assert msg["player_id"] == buyer
            other = 3 - buyer
            connection.receive_presentation_ack(
                msg["request_id"], connection._player_ws[other], other
            )
            assert not connection._presentation_ack_ready.is_set()
            connection.receive_presentation_ack(
                msg["request_id"], connection._player_ws[buyer], buyer
            )
            assert connection._presentation_ack_ready.is_set()

    def run_one_purchase(loop):
        loop._execute_event(BuyShopEvent(player_id=buyer, square_id=10))

    monkeypatch.setattr(connection, "_broadcast", capture)
    monkeypatch.setattr(GameLoop, "run", run_one_purchase)
    server._run_game(session)
    requests = [msg for msg in messages if msg["msg"] == "presentation_request"]
    assert len(requests) == int(enabled)
    if enabled:
        state, request, resolution = messages[:3]
        assert state["msg"] == "state_sync"
        assert state["state"]["board"]["squares"][10]["property_owner"] == buyer
        assert request["type"] == "shop_purchase"
        assert request["data"]["buyer_id"] == buyer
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
