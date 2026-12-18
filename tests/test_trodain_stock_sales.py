"""Exercise a whole turn through the courtyard server's serialized socket messages."""

from unittest.mock import Mock

import pytest

from road_to_riches.ai.basic.client import BasicAIClient
from road_to_riches.engine.game_loop import GameConfig, GameLoop
from road_to_riches.events.game_events import BuyStockEvent, SellStockEvent
from road_to_riches.events.turn_events import InitBuyStockEvent, StockFluctuationEvent
from road_to_riches.models.serialize import game_state_from_dict
from road_to_riches.protocol import InputRequest, InputRequestType, decode
from road_to_riches.server.server_input import AIPacing, WebSocketPlayerInput

BOARD = "boards/conversion_tests/trodain/trodain.json"


class NextTurn(Exception):
    """Stop the real game loop once it asks the next player to roll."""


@pytest.mark.parametrize(
    "liquidation, seller, held, sold, other_shares",
    [
        pytest.param(False, 0, 17, 10, 8, id="voluntary-partial"),
        pytest.param(False, 0, 10, 10, 0, id="voluntary-no-holders-left"),
        pytest.param(True, 0, 10, 10, 8, id="liquidation-sell-all"),
        pytest.param(True, 1, 10, 10, 0, id="ai-liquidation-no-holders-left"),
        pytest.param(False, 0, 9, 9, 8, id="below-threshold"),
    ],
)
def test_sale_broadcasts_one_price_change_at_settlement(
    monkeypatch, liquidation, seller, held, sold, other_shares
):
    adapter = WebSocketPlayerInput(Mock(), game_id="default", ai_pacing=AIPacing(0, 0))
    game = GameLoop(
        GameConfig(BOARD, starting_player_index=seller),
        adapter,
        shop_purchase_presentations=True,
    )
    player = game.state.players[seller]
    player.position, player.from_square = 1, 0
    player.owned_stock = {1: held}
    if other_shares:
        game.state.players[2].owned_stock = {1: other_shares}
    if liquidation:
        # The next shop charges 89G. A 49G shortfall requires ten 5G shares.
        player.ready_cash = 40
        game.state.board.squares[2].property_owner = 3
        game.state.players[3].owned_properties = [2]
    monkeypatch.setattr("road_to_riches.events.turn_events.roll_dice", lambda maximum: 1)

    sockets = [object() for _ in game.state.players]
    for seat, socket in enumerate(sockets):
        adapter.set_client_for_player(seat, socket)
    ai = BasicAIClient(seller, delay=0, presentation_delay=0) if seller else None
    actions = iter(["roll"] if liquidation else ["sell_stock", "roll"])
    messages = []

    def deliver(socket, raw):
        msg = decode(raw)
        if socket is sockets[0]:
            messages.append(msg)
        if socket is not sockets[seller]:
            return
        if msg["msg"] == "state_sync" and ai:
            ai.state = game_state_from_dict(msg["state"])
        elif msg["msg"] == "input_request":
            if msg["player_id"] != seller:
                assert msg["type"] == "PRE_ROLL"
                raise NextTurn
            if ai:
                req = InputRequest(InputRequestType(msg["type"]), seller, msg["data"])
                response = ai.response_message(req)
                assert response is not None
                value = response["value"]
            elif msg["type"] == "PRE_ROLL":
                value = next(actions)
            else:
                value = {
                    "SELL_STOCK": [1, sold],
                    "CHOOSE_PATH": 2,
                    "CONFIRM_STOP": True,
                    "BUY_SHOP": False,
                    "LIQUIDATION": ["stock", 1, sold],
                }[msg["type"]]
            assert adapter.receive_response(value, socket, seller)
        elif msg["msg"] == "presentation_request":
            assert msg["player_id"] == seller
            other = (seller + 1) % 4
            adapter.receive_presentation_ack(msg["request_id"], sockets[other], other)
            assert not adapter._presentation_ack_ready.is_set()
            if ai:
                assert ai.presentation_ack_message(msg["request_id"], msg["player_id"])
            adapter.receive_presentation_ack(msg["request_id"], socket, seller)
            assert adapter._presentation_ack_ready.is_set()

    # Only the transport is synchronous. Keep server encoding, routing and acknowledgments.
    monkeypatch.setattr(adapter, "_send_raw", deliver)
    with pytest.raises(NextTurn):
        game.run()

    assert player.owned_stock.get(1, 0) == held - sold
    if liquidation:
        assert player.ready_cash == 1
    (receipt,) = [m for m in messages if m.get("type") == "stock_trade"]
    assert receipt["data"] == {
        "player_id": seller,
        "district_id": 1,
        "side": "sell",
        "quantity": sold,
        "unit_price": 5,
        "total": 5 * sold,
        "shares_after": held - sold,
        "cash_after": 1 if liquidation else game.state.board.starting_cash + 5 * sold,
    }
    confirmation = messages.index(receipt)
    filled = game_state_from_dict(messages[confirmation - 1]["state"])
    assert filled.stock.get_price(1).current_price == 5
    assert filled.current_player.owned_stock.get(1, 0) == held - sold
    assert filled.current_player.ready_cash == receipt["data"]["cash_after"]
    assert messages[confirmation + 1]["msg"] == "presentation_resolved"
    assert messages[confirmation + 1]["request_id"] == receipt["request_id"]
    if not liquidation:
        assert any(
            m.get("type") == "PRE_ROLL" and m.get("player_id") == seller
            for m in messages[confirmation + 2 :]
        )
    changes = [m for m in messages if m.get("type") == "stock_price_changed"]
    if sold < 10:
        assert not changes
        return
    (change,) = changes
    assert change["msg"] == "presentation_request"
    assert change["player_id"] == seller
    quantities = [0, 0, other_shares, 0]
    quantities[seller] = held - sold
    assert change["data"] == {
        "player_id": seller,
        "district_id": 1,
        "old_price": 5,
        "new_price": 4,
        "delta": -1,
        "cause_event": "StockFluctuationEvent",
        "holdings": [
            {"player_id": i, "quantity": q, "value_change": -q} for i, q in enumerate(quantities)
        ],
    }
    index = messages.index(change)
    assert index > confirmation + 1
    # The sale credits cash first. Its deferred price impact belongs to settlement.
    trigger = "LIQUIDATION" if liquidation else "CONFIRM_STOP"
    assert any(m.get("type") == trigger for m in messages[:index])
    assert messages[index - 1]["msg"] == "state_sync"
    settled = game_state_from_dict(messages[index - 1]["state"])
    assert settled.current_player.player_id == seller
    assert settled.stock.get_price(1).current_price == 4
    assert settled.stock.get_price(1).pending_fluctuation == 0
    assert messages[index + 1]["msg"] == "presentation_resolved"
    assert messages[index + 1]["request_id"] == change["request_id"]


@pytest.mark.parametrize("order", [None, (1, 0), (1, 7), (1, 12)])
def test_bank_order_only_confirms_filled_purchases(order):
    adapter = Mock()
    adapter.choose_stock_buy.return_value = order
    game = GameLoop(GameConfig(BOARD), adapter, shop_purchase_presentations=True)
    buyer = game.state.players[2]
    buyer.owned_stock = {1: 3}
    cash = buyer.ready_cash
    game._execute_event(InitBuyStockEvent(player_id=2))
    if not order or order[1] == 0:
        assert game.pipeline.is_empty
        adapter.present.assert_not_called()
        return
    trade = game.pipeline.process_next(game.state)
    assert isinstance(trade, BuyStockEvent)
    game._dispatch(trade)
    adapter.present.assert_called_once()
    request = adapter.present.call_args.args[1]
    assert request.presentation_type == "stock_trade"
    assert request.player_id == 2
    assert request.data == {
        "player_id": 2,
        "district_id": 1,
        "side": "buy",
        "quantity": order[1],
        "unit_price": 5,
        "total": 5 * order[1],
        "shares_after": 3 + order[1],
        "cash_after": cash - 5 * order[1],
    }
    game._execute_event(StockFluctuationEvent(player_id=2))
    expected = ["stock_trade"]
    if order[1] >= 10:
        expected.append("stock_price_changed")
    assert [c.args[1].presentation_type for c in adapter.present.call_args_list] == expected


def test_receipts_are_opt_in_and_use_actual_fills():
    adapter = Mock()
    game = GameLoop(GameConfig(BOARD), adapter)
    game._execute_event(BuyStockEvent(0, 1, 7))
    game._execute_event(SellStockEvent(0, 1, 2))
    adapter.present.assert_not_called()
    game = GameLoop(
        GameConfig(BOARD), adapter, saved_state=game.state, shop_purchase_presentations=True
    )
    filled = game._execute_event(SellStockEvent(0, 1, 8))
    assert filled.log_message() == "Player 0 sold 5 stock in district 1."
    game._execute_event(SellStockEvent(0, 1, 8))
    adapter.present.assert_called_once()
    request = adapter.present.call_args.args[1]
    assert request.data["quantity"] == 5
    assert request.data["total"] == 25
