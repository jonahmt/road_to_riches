"""Tests for the GameLoop orchestrator (game_loop.py).

Uses unittest.mock.create_autospec(PlayerInput) per the testing framework
decision documented in road_to_riches-le9. Each test configures only the
mock methods it expects to be called.
"""

from __future__ import annotations

import json
import threading
from unittest.mock import create_autospec

import pytest

from road_to_riches.board import load_board
from road_to_riches.engine.bankruptcy import LiquidationAuctionSellEvent
from road_to_riches.engine.game_loop import GameConfig, GameLog, GameLoop, PlayerInput
from road_to_riches.events.event import GameEvent
from road_to_riches.events.game_events import (
    AuctionSellEvent,
    BuyShopEvent,
    BuyStockEvent,
    BuyVacantPlotEvent,
    CollectSuitEvent,
    ForcedBuyoutEvent,
    InvestInShopEvent,
    PayRentEvent,
    PresentationBarrierEvent,
    RenovatePropertyEvent,
    SellStockEvent,
    TransferPropertyEvent,
    WarpEvent,
)
from road_to_riches.events.pipeline import EventPipeline
from road_to_riches.events.turn_events import (
    AdvanceTurnEvent,
    BankruptcyCheckEvent,
    EndTurnEvent,
    GameOverCheckEvent,
    InitBuyShopEvent,
    InitBuyStockEvent,
    InitBuyVacantPlotEvent,
    InitCannonEvent,
    InitForcedBuyoutEvent,
    InitInvestEvent,
    InitRenovateEvent,
    InitSellStockEvent,
    MoveEvent,
    PassActionEvent,
    RollEvent,
    StockFluctuationEvent,
    StopActionEvent,
    TickStatusesEvent,
    TurnEvent,
    WillMoveEvent,
)
from road_to_riches.models.game_state import GameState
from road_to_riches.models.player_state import PlayerState
from road_to_riches.models.suit import Suit

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_mock_input() -> PlayerInput:
    """Create a PlayerInput autospec mock with no-op defaults for notifications."""
    mock = create_autospec(PlayerInput, instance=True)
    mock.notify.return_value = None
    mock.notify_dice.return_value = None
    mock.retract_log.return_value = None
    return mock


def _make_game(num_players: int = 4) -> tuple[GameState, EventPipeline]:
    """Create a GameState from test_board.json with the given number of players."""
    board, stock = load_board("boards/test_board.json")
    players = [PlayerState(player_id=i, position=0, ready_cash=1500) for i in range(num_players)]
    return GameState(board=board, stock=stock, players=players), EventPipeline()


def _make_loop(num_players: int = 4, mock_input: PlayerInput | None = None) -> GameLoop:
    """Create a GameLoop with a mock PlayerInput, ready for testing."""
    state, _ = _make_game(num_players)
    inp = mock_input or _make_mock_input()
    config = GameConfig(board_path="boards/test_board.json", num_players=num_players)
    loop = GameLoop(config, inp, saved_state=state)
    return loop


def _drain_pipeline(loop: GameLoop, max_events: int = 50) -> list[GameEvent]:
    """Process events in the pipeline, returning them in order.

    Stops after max_events to prevent infinite loops from unconfigured mocks.
    """
    events = []
    for _ in range(max_events):
        if loop.pipeline.is_empty:
            break
        ev = loop.pipeline.process_next(loop.state)
        if ev is None:
            break
        loop._dispatch(ev)
        events.append(ev)
    return events


def _event_types(events: list[GameEvent]) -> list[type]:
    return [type(e) for e in events]


# ===========================================================================
# GameLog tests
# ===========================================================================


class TestGameLog:
    def test_log_and_clear(self):
        log = GameLog()
        log.log("hello")
        log.log("world")
        assert log.messages == ["hello", "world"]
        assert log.total_count == 2

        log.clear()
        assert log.messages == []
        assert log.total_count == 2  # flushed count preserved

    def test_total_count_after_mixed(self):
        log = GameLog()
        log.log("a")
        log.clear()
        log.log("b")
        log.log("c")
        assert log.total_count == 3


# ===========================================================================
# GameLoop initialization
# ===========================================================================


class TestGameLoopInit:
    def test_creates_players_from_config(self):
        inp = _make_mock_input()
        config = GameConfig(
            board_path="boards/test_board.json",
            num_players=2,
            starting_player_index=0,
        )
        loop = GameLoop(config, inp)
        assert len(loop.state.players) == 2
        assert all(p.ready_cash == 1500 for p in loop.state.players)

    def test_can_fix_starting_player_for_tests(self):
        inp = _make_mock_input()
        config = GameConfig(
            board_path="boards/test_board.json",
            num_players=3,
            starting_player_index=2,
        )
        loop = GameLoop(config, inp)

        assert loop.state.current_player.player_id == 2

    def test_randomizes_starting_player_for_new_games(self, monkeypatch):
        monkeypatch.setattr("road_to_riches.engine.game_loop.random.randrange", lambda n: 1)
        inp = _make_mock_input()
        config = GameConfig(board_path="boards/test_board.json", num_players=3)
        loop = GameLoop(config, inp)

        assert loop.state.current_player.player_id == 1

    def test_rejects_invalid_starting_player_index(self):
        inp = _make_mock_input()
        config = GameConfig(
            board_path="boards/test_board.json",
            num_players=2,
            starting_player_index=2,
        )

        try:
            GameLoop(config, inp)
        except ValueError as exc:
            assert str(exc) == "starting_player_index must reference an existing player"
        else:
            raise AssertionError("expected invalid starting_player_index to raise")

    def test_uses_saved_state(self):
        state, _ = _make_game(2)
        state.players[0].ready_cash = 9999
        inp = _make_mock_input()
        config = GameConfig(
            board_path="boards/test_board.json",
            num_players=2,
            starting_player_index=1,
        )
        loop = GameLoop(config, inp, saved_state=state)
        assert loop.state.players[0].ready_cash == 9999
        assert loop.state.current_player_index == 0

    def test_resume_reenters_pre_roll_for_saved_current_player(self):
        state, _ = _make_game(3)
        state.current_player_index = 2
        inp = _make_mock_input()
        config = GameConfig(board_path="boards/test_board.json", num_players=3)
        loop = GameLoop(config, inp, saved_state=state)

        def stop_after_prompt(state, player_id, log):
            loop.game_over = True
            return "info"

        inp.choose_pre_roll_action.side_effect = stop_after_prompt

        loop.run()

        inp.choose_pre_roll_action.assert_called_once()
        assert inp.choose_pre_roll_action.call_args.args[1] == 2
        assert loop.state.current_player_index == 2


class TestDiagnosticLog:
    def test_records_messages_and_events_append_only(self, tmp_path):
        state, _ = _make_game(2)
        inp = _make_mock_input()
        path = tmp_path / "game.jsonl"
        config = GameConfig(
            board_path="boards/test_board.json",
            num_players=2,
            diagnostic_log_path=str(path),
        )
        loop = GameLoop(config, inp, saved_state=state)

        loop.log.log("manual note")
        loop._execute_event(BuyStockEvent(player_id=0, district_id=0, quantity=1))

        records = [json.loads(line) for line in path.read_text().splitlines()]

        assert [record["sequence"] for record in records] == [1, 2, 3]
        assert records[0]["kind"] == "message"
        assert records[0]["message"] == "manual note"
        assert records[1]["kind"] == "message"
        assert records[2]["kind"] == "event"
        assert records[2]["event"]["event_type"] == "BuyStockEvent"
        assert records[2]["event"]["quantity"] == 1

    def test_records_player_input_results(self, tmp_path):
        state, _ = _make_game(2)
        inp = _make_mock_input()
        inp.choose_pre_roll_action.return_value = "roll"
        path = tmp_path / "game.jsonl"
        config = GameConfig(
            board_path="boards/test_board.json",
            num_players=2,
            diagnostic_log_path=str(path),
        )
        loop = GameLoop(config, inp, saved_state=state)

        assert loop.input.choose_pre_roll_action(loop.state, 0, loop.log) == "roll"

        records = [json.loads(line) for line in path.read_text().splitlines()]

        assert records == [
            {
                "current_player": 0,
                "kind": "input",
                "method": "choose_pre_roll_action",
                "player_id": 0,
                "result": "roll",
                "sequence": 1,
                "timestamp": records[0]["timestamp"],
            }
        ]

    def test_records_presentation_request_and_acknowledgment(self, tmp_path):
        from road_to_riches.protocol import PresentationRequest

        state, _ = _make_game(2)
        path = tmp_path / "game.jsonl"
        loop = GameLoop(
            GameConfig(
                board_path="boards/test_board.json",
                num_players=2,
                diagnostic_log_path=str(path),
            ),
            _make_mock_input(),
            saved_state=state,
        )
        request = PresentationRequest(
            request_id="presentation-1",
            presentation_type="promotion_completed",
            player_id=0,
            data={"next_level": 2},
        )

        loop.input.present(loop.state, request)

        records = [json.loads(line) for line in path.read_text().splitlines()]
        assert [record["action"] for record in records] == ["requested", "acknowledged"]
        assert all(record["request_id"] == "presentation-1" for record in records)


# ===========================================================================
# Turn lifecycle: TurnEvent → RollEvent → WillMoveEvent flow
# ===========================================================================


class TestTurnEvent:
    def test_roll_action_enqueues_roll_event(self):
        loop = _make_loop()
        loop.input.choose_pre_roll_action.return_value = "roll"

        turn = TurnEvent(player_id=0)
        loop.pipeline.enqueue(turn)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(turn)

        # Pipeline should have RollEvent
        assert not loop.pipeline.is_empty
        ev = loop.pipeline.process_next(loop.state)
        assert isinstance(ev, RollEvent)

    def test_sell_stock_action_enqueues_init_and_re_enqueues_turn(self):
        loop = _make_loop()
        loop.input.choose_pre_roll_action.return_value = "sell_stock"

        turn = TurnEvent(player_id=0)
        loop.pipeline.enqueue(turn)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(turn)

        types = []
        while not loop.pipeline.is_empty:
            ev = loop.pipeline.process_next(loop.state)
            types.append(type(ev))
        assert InitSellStockEvent in types
        assert TurnEvent in types

    def test_unknown_action_re_enqueues_turn(self):
        loop = _make_loop()
        loop.input.choose_pre_roll_action.return_value = "info"

        turn = TurnEvent(player_id=0)
        loop.pipeline.enqueue(turn)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(turn)

        ev = loop.pipeline.process_next(loop.state)
        assert isinstance(ev, TurnEvent)

    def test_forced_roll_enqueues_roll_with_forced_value(self):
        loop = _make_loop()
        loop.input.choose_pre_roll_action.return_value = "roll_3"

        turn = TurnEvent(player_id=0)
        loop.pipeline.enqueue(turn)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(turn)

        ev = loop.pipeline.process_next(loop.state)
        assert isinstance(ev, RollEvent)
        assert ev.forced_roll == 3

    def test_turn_header_logged_once(self):
        loop = _make_loop()
        loop.input.choose_pre_roll_action.side_effect = ["info", "roll"]

        # First TurnEvent: should log header
        turn = TurnEvent(player_id=0)
        loop.pipeline.enqueue(turn)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(turn)

        header_count = sum(1 for m in loop.log.messages if "Player 0's turn" in m)
        assert header_count == 1

        # Second TurnEvent (re-enqueue): should NOT log header again
        ev = loop.pipeline.process_next(loop.state)
        assert isinstance(ev, TurnEvent)
        loop._dispatch(ev)

        header_count = sum(1 for m in loop.log.messages if "Player 0's turn" in m)
        assert header_count == 1  # still 1, not 2


class TestRollEvent:
    def test_roll_event_logs_and_enqueues_will_move(self):
        loop = _make_loop()
        roll = RollEvent(player_id=0, forced_roll=4)
        loop.pipeline.enqueue(roll)
        processed = loop.pipeline.process_next(loop.state)
        loop._dispatch(processed)

        assert processed.get_result() == 4
        assert any("rolls a 4" in m for m in loop.log.messages)
        loop.input.notify_dice.assert_called_with(
            4,
            4,
            purpose="movement",
            animate=False,
        )

        # Follow-up WillMoveEvent should be in the queue
        ev = loop.pipeline.process_next(loop.state)
        assert isinstance(ev, WillMoveEvent)
        assert ev.remaining == 4


# ===========================================================================
# Movement: WillMoveEvent, MoveEvent, undo
# ===========================================================================


class TestWillMoveEvent:
    def test_no_remaining_auto_stops(self):
        """When remaining=0 and no undo, auto-enqueues stop+end."""
        loop = _make_loop()
        wm = WillMoveEvent(player_id=0, total_roll=3, remaining=0)
        loop.pipeline.enqueue(wm)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(wm)

        # Check the queued events without dispatching (to avoid infinite loops)
        queued = list(loop.pipeline._queue)
        queued_types = [type(e) for e in queued]
        assert StopActionEvent in queued_types
        assert EndTurnEvent in queued_types

    def test_choose_path_enqueues_move_pass_willmove(self):
        """Choosing a valid path enqueues Move → Pass → WillMove."""
        loop = _make_loop()
        # Player at square 0, from_square None. Test board: sq 0 → sq 1 or sq 17.
        loop.state.players[0].position = 0
        loop.state.players[0].from_square = 17  # came from 17, so next is 1

        loop.input.choose_path.return_value = 1

        wm = WillMoveEvent(player_id=0, total_roll=3, remaining=3)
        loop.pipeline.enqueue(wm)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(wm)

        queued = list(loop.pipeline._queue)
        queued_types = [type(e) for e in queued]
        assert MoveEvent in queued_types
        assert PassActionEvent in queued_types
        assert WillMoveEvent in queued_types

    def test_choose_undo_calls_undo(self):
        """Choosing 'undo' triggers the undo path."""
        loop = _make_loop()
        loop.state.players[0].position = 1
        loop.state.players[0].from_square = 0

        # Set up a snapshot so undo is possible
        loop._take_snapshot(0, 3)
        loop._move_log_checkpoints.append(0)

        loop.input.choose_path.return_value = "undo"

        wm = WillMoveEvent(player_id=0, total_roll=3, remaining=2)
        loop.pipeline.enqueue(wm)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(wm)

        # After undo, a new WillMoveEvent should be enqueued with restored remaining
        ev = loop.pipeline.process_next(loop.state)
        assert isinstance(ev, WillMoveEvent)
        assert ev.remaining == 3  # restored to pre-move remaining

    def test_confirm_stop_false_undoes(self):
        """When remaining=0 with undo available, declining confirm triggers undo."""
        loop = _make_loop()
        loop.state.players[0].position = 1
        loop.state.players[0].from_square = 0

        loop._take_snapshot(0, 1)
        loop._move_log_checkpoints.append(0)

        loop.input.confirm_stop.return_value = False

        wm = WillMoveEvent(player_id=0, total_roll=3, remaining=0)
        loop.pipeline.enqueue(wm)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(wm)

        # Should re-enqueue WillMoveEvent with restored remaining
        ev = loop.pipeline.process_next(loop.state)
        assert isinstance(ev, WillMoveEvent)
        assert ev.remaining == 1

    def test_invalid_path_retries(self):
        """Invalid path choice re-enqueues WillMoveEvent."""
        loop = _make_loop()
        loop.state.players[0].position = 0
        loop.state.players[0].from_square = 17

        loop.input.choose_path.return_value = 999  # invalid

        wm = WillMoveEvent(player_id=0, total_roll=3, remaining=3)
        loop.pipeline.enqueue(wm)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(wm)

        ev = loop.pipeline.process_next(loop.state)
        assert isinstance(ev, WillMoveEvent)
        assert any("Invalid" in m for m in loop.log.messages)


class TestMoveEvent:
    def test_move_updates_position_and_logs(self):
        loop = _make_loop()
        loop._current_dice_roll = 3

        move = MoveEvent(player_id=0, from_sq=0, to_sq=1, remaining=2)
        loop.pipeline.enqueue(move)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(move)

        assert loop.state.players[0].position == 1
        assert any("Moved to square 1" in m for m in loop.log.messages)
        loop.input.notify_dice.assert_called_with(3, 2)


class TestCollectSuitPresentation:
    def test_new_suit_refreshes_state_then_emits_animation_facts(self):
        loop = _make_loop()
        event = CollectSuitEvent(player_id=0, suit="SPADE")
        loop.pipeline.enqueue(event)
        processed = loop.pipeline.process_next(loop.state)
        loop._dispatch(processed)

        assert loop.state.players[0].suits[Suit.SPADE] == 1
        loop.input.notify.assert_called_once_with(loop.state, loop.log)
        loop.input.notify_ui.assert_called_once_with(
            "suit_collected",
            {"player_id": 0, "suit": "SPADE", "square_id": 0},
        )

    def test_duplicate_standard_suit_does_not_replay_animation(self):
        loop = _make_loop()
        loop.state.players[0].suits[Suit.SPADE] = 1
        event = CollectSuitEvent(player_id=0, suit="SPADE")
        loop.pipeline.enqueue(event)
        processed = loop.pipeline.process_next(loop.state)
        loop._dispatch(processed)

        loop.input.notify.assert_not_called()
        loop.input.notify_ui.assert_not_called()

    def test_undo_then_recross_emits_a_fresh_collection_notification(self):
        loop = _make_loop()
        player = loop.state.players[0]
        player.position = 2
        player.from_square = 1
        loop.input.choose_path.side_effect = [3, "undo", 3]
        loop.pipeline.enqueue(WillMoveEvent(player_id=0, total_roll=2, remaining=2))

        # Cross square 3 and collect its spade.
        for _ in range(4):
            event = loop.pipeline.process_next(loop.state)
            assert event is not None
            loop._dispatch(event)

        assert player.suits == {Suit.SPADE: 1}
        assert loop.input.notify_ui.call_count == 1

        # Undo at the next path prompt, restoring the pre-step suit state.
        event = loop.pipeline.process_next(loop.state)
        assert isinstance(event, WillMoveEvent)
        loop._dispatch(event)
        assert player.position == 2
        assert player.suits == {}

        # Re-cross the same square. This is a new authoritative collection.
        for _ in range(4):
            event = loop.pipeline.process_next(loop.state)
            assert event is not None
            loop._dispatch(event)

        assert player.suits == {Suit.SPADE: 1}
        assert loop.input.notify_ui.call_args_list == [
            (
                (
                    "suit_collected",
                    {"player_id": 0, "suit": "SPADE", "square_id": 3},
                ),
                {},
            ),
            (
                (
                    "suit_collected",
                    {"player_id": 0, "suit": "SPADE", "square_id": 3},
                ),
                {},
            ),
        ]


class TestUndo:
    def test_undo_restores_position_and_cash(self):
        loop = _make_loop()
        p = loop.state.players[0]
        p.position = 0
        p.ready_cash = 1500

        # Take snapshot at position 0
        loop._take_snapshot(0, 3)
        loop._move_log_checkpoints.append(loop.log.total_count)

        # Simulate a move + cash change
        p.position = 1
        p.ready_cash = 1400

        loop._undo_move(0, total_roll=3)

        assert p.position == 0
        assert p.ready_cash == 1500

    def test_undo_restores_stock_purchase_state(self):
        loop = _make_loop()
        p = loop.state.players[0]
        p.position = 0
        p.ready_cash = 1500
        p.owned_stock = {0: 3}
        loop.state.stock.get_price(0).pending_fluctuation = 2

        loop._take_snapshot(0, 3)
        loop._move_log_checkpoints.append(loop.log.total_count)

        BuyStockEvent(player_id=0, district_id=0, quantity=10).execute(loop.state)
        assert p.owned_stock[0] == 13
        assert loop.state.stock.get_price(0).pending_fluctuation > 2

        loop._undo_move(0, total_roll=3)

        assert p.ready_cash == 1500
        assert p.owned_stock == {0: 3}
        assert loop.state.stock.get_price(0).pending_fluctuation == 2

    def test_undo_bank_pass_stock_purchase_restores_cash_holdings_and_pending_price(self):
        loop = _make_loop()
        p = loop.state.players[0]
        p.position = 17
        p.from_square = 16
        p.ready_cash = 1500
        price = loop.state.stock.get_price(0)
        starting_cash = p.ready_cash
        starting_stock = dict(p.owned_stock)
        starting_pending = price.pending_fluctuation

        loop.input.choose_path.return_value = 0
        loop.input.choose_stock_buy.return_value = (0, 10)
        loop.pipeline.enqueue(WillMoveEvent(player_id=0, total_roll=2, remaining=2))

        for _ in range(5):
            ev = loop.pipeline.process_next(loop.state)
            assert ev is not None
            loop._dispatch(ev)

        assert p.position == 0
        assert p.ready_cash == starting_cash - 10 * price.current_price
        assert p.owned_stock == {0: 10}
        assert price.pending_fluctuation > starting_pending

        loop.input.choose_path.return_value = "undo"
        ev = loop.pipeline.process_next(loop.state)
        assert isinstance(ev, WillMoveEvent)
        loop._dispatch(ev)

        assert p.position == 17
        assert p.from_square == 16
        assert p.ready_cash == starting_cash
        assert p.owned_stock == starting_stock
        assert price.pending_fluctuation == starting_pending

    def test_undo_clears_pipeline(self):
        loop = _make_loop()
        loop._take_snapshot(0, 3)
        loop._move_log_checkpoints.append(0)

        # Add some events to pipeline
        loop.pipeline.enqueue(PassActionEvent(player_id=0, square_id=1))
        loop.pipeline.enqueue(WillMoveEvent(player_id=0, total_roll=3, remaining=2))

        loop._undo_move(0, total_roll=3)

        # Pipeline should only have the new WillMoveEvent
        assert not loop.pipeline.is_empty
        ev = loop.pipeline.process_next(loop.state)
        assert isinstance(ev, WillMoveEvent)
        assert loop.pipeline.is_empty

    def test_retract_log_called_on_undo(self):
        loop = _make_loop()

        # Log some messages, then checkpoint, then more messages
        loop.log.log("before")
        loop.log.clear()  # flush 1 message
        loop._take_snapshot(0, 3)
        loop._move_log_checkpoints.append(loop.log.total_count)  # checkpoint at 1

        loop.log.log("after move 1")
        loop.log.log("after move 2")

        loop._undo_move(0, total_roll=3)

        # The 2 "after" messages should be removed from unflushed buffer
        assert "after move 1" not in loop.log.messages
        assert "after move 2" not in loop.log.messages


# ===========================================================================
# EndTurnEvent → sub-events
# ===========================================================================


class TestEndTurnEvent:
    def test_end_turn_produces_sub_events(self):
        loop = _make_loop()
        end = EndTurnEvent(player_id=0)
        loop.pipeline.enqueue(end)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(end)

        queued = list(loop.pipeline._queue)
        queued_types = [type(e) for e in queued]
        assert BankruptcyCheckEvent in queued_types
        assert StockFluctuationEvent in queued_types
        assert TickStatusesEvent in queued_types
        assert GameOverCheckEvent in queued_types
        assert AdvanceTurnEvent in queued_types


class TestDistrictShopExpansion:
    def test_first_shop_stays_quiet_then_second_and_third_use_settled_metrics(self):
        loop = _make_loop()
        loop._execute_event(BuyShopEvent(player_id=0, square_id=4))
        loop.input.show_district_shop_expansion.assert_not_called()
        loop._execute_event(BuyShopEvent(player_id=0, square_id=1))

        data = loop.input.show_district_shop_expansion.call_args.args[1]
        assert data == {
            "player_id": 0,
            "district_id": 0,
            "acquired_square_id": 1,
            "previous_owned_count": 1,
            "owned_count": 2,
            "total_shops": 3,
            "shops": [
                {"square_id": 1, "old_owned_count": 1, "old_rent": 30, "new_rent": 45,
                 "old_max_capital": 100, "new_max_capital": 250},
                {"square_id": 4, "old_owned_count": 1, "old_rent": 26, "new_rent": 39,
                 "old_max_capital": 90, "new_max_capital": 225},
            ],
            "cause_event": "BuyShopEvent",
        }
        loop._execute_event(BuyShopEvent(player_id=0, square_id=2))
        data = loop.input.show_district_shop_expansion.call_args.args[1]
        assert data["owned_count"] == 3
        assert [shop["square_id"] for shop in data["shops"]] == [1, 2, 4]
        assert [shop["old_owned_count"] for shop in data["shops"]] == [2, 1, 2]
        assert [shop["new_rent"] for shop in data["shops"]] == [112, 165, 97]
        assert [shop["new_max_capital"] for shop in data["shops"]] == [1000, 1300, 900]

        loop._execute_event(InvestInShopEvent(player_id=0, square_id=1, amount=10))
        loop.input.notify(loop.state, loop.log)
        assert loop.input.show_district_shop_expansion.call_count == 2

    @pytest.mark.parametrize(("event", "previous_owner"), [
        (ForcedBuyoutEvent(buyer_id=1, square_id=2), 0),
        (TransferPropertyEvent(from_player_id=0, to_player_id=1, square_id=2, price=300), 0),
        (AuctionSellEvent(seller_id=0, square_id=2, winner_id=1, winning_bid=300), 0),
        (LiquidationAuctionSellEvent(square_id=2, winner_id=1, winning_bid=300), None),
    ])
    def test_transfer_expands_the_actual_buyer_district(self, event, previous_owner):
        loop = _make_loop()
        loop._execute_event(BuyShopEvent(player_id=1, square_id=1))
        if previous_owner is not None:
            loop._execute_event(BuyShopEvent(player_id=previous_owner, square_id=2))
        loop._execute_event(event)

        data = loop.input.show_district_shop_expansion.call_args.args[1]
        assert data["player_id"] == 1
        assert data["owned_count"] == 2
        assert data["cause_event"] == event.event_type
        assert data["shops"][1] == {
            "square_id": 2, "old_owned_count": 1, "old_rent": 44, "new_rent": 66,
            "old_max_capital": 130, "new_max_capital": 325,
        }


class TestStockPricePresentations:
    def test_immediate_investment_change_opens_district_presentation(self):
        loop = _make_loop(num_players=3)
        shop = loop.state.board.squares[1]
        shop.property_owner = 0
        loop.state.players[0].owned_properties.append(1)
        loop.state.players[1].owned_stock = {0: 12}
        price_before = loop.state.stock.get_price(0).current_price

        loop._execute_event(InvestInShopEvent(player_id=0, square_id=1, amount=100))

        request = loop.input.present.call_args.args[1]
        price_after = loop.state.stock.get_price(0).current_price
        assert price_after > price_before
        assert request.presentation_type == "stock_price_changed"
        assert request.player_id == 0
        assert request.data == {
            "player_id": 0,
            "district_id": 0,
            "old_price": price_before,
            "new_price": price_after,
            "delta": price_after - price_before,
            "holdings": [
                {"player_id": 0, "quantity": 0, "value_change": 0},
                {
                    "player_id": 1,
                    "quantity": 12,
                    "value_change": 12 * (price_after - price_before),
                },
                {"player_id": 2, "quantity": 0, "value_change": 0},
            ],
            "cause_event": "InvestInShopEvent",
        }

    def test_stock_purchase_waits_until_end_turn_fluctuation_is_applied(self):
        loop = _make_loop(num_players=2)
        loop._execute_event(BuyStockEvent(player_id=0, district_id=0, quantity=10))

        loop.input.present.assert_not_called()
        price_before = loop.state.stock.get_price(0).current_price

        loop._execute_event(StockFluctuationEvent(player_id=0))

        request = loop.input.present.call_args.args[1]
        assert request.presentation_type == "stock_price_changed"
        assert request.player_id == 0
        assert request.data["old_price"] == price_before
        assert request.data["new_price"] > price_before
        assert request.data["cause_event"] == "StockFluctuationEvent"

    def test_stock_sale_presents_decrease_only_when_end_turn_applies_it(self):
        loop = _make_loop(num_players=2)
        loop.state.players[0].owned_stock = {0: 20}
        loop._execute_event(SellStockEvent(player_id=0, district_id=0, quantity=10))

        loop.input.present.assert_not_called()
        price_before = loop.state.stock.get_price(0).current_price

        loop._execute_event(StockFluctuationEvent(player_id=0))

        request = loop.input.present.call_args.args[1]
        assert request.presentation_type == "stock_price_changed"
        assert request.data["old_price"] == price_before
        assert request.data["new_price"] < price_before
        assert request.data["delta"] < 0


# ===========================================================================
# StopAction → Init event → mutation event flow
# ===========================================================================


class TestStopAction:
    def test_stop_on_empty_shop_enqueues_init_buy(self):
        """Landing on an unowned shop enqueues InitBuyShopEvent."""
        loop = _make_loop()
        p = loop.state.players[0]
        p.position = 1  # SHOP square, district 0

        stop = StopActionEvent(player_id=0, square_id=1)
        loop.pipeline.enqueue(stop)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(stop)

        queued = list(loop.pipeline._queue)
        queued_types = [type(e) for e in queued]
        assert InitBuyShopEvent in queued_types


# ===========================================================================
# Init event handlers
# ===========================================================================


class TestInitBuyShop:
    def test_accept_enqueues_buy_shop_event(self):
        loop = _make_loop()
        loop.input.choose_buy_shop.return_value = True

        init = InitBuyShopEvent(player_id=0, square_id=1, cost=200)
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        queued = list(loop.pipeline._queue)
        assert len(queued) == 1
        assert isinstance(queued[0], BuyShopEvent)
        assert queued[0].square_id == 1

    def test_decline_enqueues_nothing(self):
        loop = _make_loop()
        loop.input.choose_buy_shop.return_value = False

        init = InitBuyShopEvent(player_id=0, square_id=1, cost=200)
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        assert loop.pipeline.is_empty


class TestInitBuyVacantPlot:
    def test_accept_enqueues_buy_vacant_plot_event(self):
        loop = _make_loop()
        loop.input.choose_buy_shop.return_value = True
        loop.input.choose_vacant_plot_type.return_value = "SHOP"

        init = InitBuyVacantPlotEvent(
            player_id=0, square_id=5, cost=250, options=["SHOP", "VP_CHECKPOINT"]
        )
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        # Check enqueued event without executing it (test board has no VP squares)
        queued = list(loop.pipeline._queue)
        assert len(queued) == 1
        assert isinstance(queued[0], BuyVacantPlotEvent)
        assert queued[0].development_type == "SHOP"

    def test_invalid_type_logs_error(self):
        loop = _make_loop()
        loop.input.choose_buy_shop.return_value = True
        loop.input.choose_vacant_plot_type.return_value = "INVALID"

        init = InitBuyVacantPlotEvent(player_id=0, square_id=5, cost=250, options=["SHOP"])
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        assert loop.pipeline.is_empty
        assert any("Invalid" in m for m in loop.log.messages)


class TestInitForcedBuyout:
    def test_landing_offers_buyout_using_actual_post_rent_cash(self):
        from road_to_riches.engine.property import current_rent
        from road_to_riches.engine.statuses import add_square_status

        for status, can_buy in [("closed", True), ("price_hike", False)]:
            loop = _make_loop()
            buyer, seller = loop.state.players[:2]
            shop = loop.state.board.squares[1]
            shop.property_owner = seller.player_id
            seller.owned_properties.append(shop.id)
            buyer.position = shop.id
            cost = 5 * shop.shop_current_value
            rent = current_rent(loop.state.board, shop)
            add_square_status(loop.state.board, shop.id, status, 100, 1)
            buyer.ready_cash = cost + (rent if status == "price_hike" else 0)
            loop.input.choose_forced_buyout.return_value = True
            loop.pipeline.enqueue(StopActionEvent(player_id=buyer.player_id, square_id=shop.id))
            while event := loop.pipeline.process_next(loop.state):
                loop._dispatch(event)
            assert loop.input.choose_forced_buyout.called == can_buy
            assert shop.property_owner == (buyer.player_id if can_buy else seller.player_id)
            assert buyer.ready_cash == (0 if can_buy else cost - rent)

    def test_accept_enqueues_forced_buyout(self):
        loop = _make_loop()
        loop.input.choose_forced_buyout.return_value = True

        init = InitForcedBuyoutEvent(player_id=0, square_id=1, buyout_cost=500)
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        queued = list(loop.pipeline._queue)
        assert len(queued) == 1
        assert isinstance(queued[0], ForcedBuyoutEvent)

    def test_decline_enqueues_nothing(self):
        loop = _make_loop()
        loop.input.choose_forced_buyout.return_value = False

        init = InitForcedBuyoutEvent(player_id=0, square_id=1, buyout_cost=500)
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        assert loop.pipeline.is_empty


class TestInitInvest:
    def test_valid_investment_enqueues_event(self):
        loop = _make_loop()
        # Give player 0 ownership of shop at square 1
        sq = loop.state.board.squares[1]
        sq.property_owner = 0
        loop.state.players[0].owned_properties.append(1)

        investable = [{"square_id": 1, "max_capital": 500}]
        loop.input.choose_investment.return_value = (1, 100)

        init = InitInvestEvent(player_id=0, investable_shops=investable)
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        queued = list(loop.pipeline._queue)
        assert len(queued) == 1
        assert isinstance(queued[0], InvestInShopEvent)
        assert queued[0].amount == 100

    def test_no_investable_shops_does_nothing(self):
        loop = _make_loop()
        init = InitInvestEvent(player_id=0, investable_shops=[])
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        assert loop.pipeline.is_empty

    def test_decline_investment_does_nothing(self):
        loop = _make_loop()
        loop.input.choose_investment.return_value = None

        init = InitInvestEvent(player_id=0, investable_shops=[{"square_id": 1, "max_capital": 500}])
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        assert loop.pipeline.is_empty

    def test_exceeds_max_capital_rejected(self):
        loop = _make_loop()
        loop.input.choose_investment.return_value = (1, 600)

        init = InitInvestEvent(player_id=0, investable_shops=[{"square_id": 1, "max_capital": 500}])
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        assert loop.pipeline.is_empty
        assert any("exceeds" in m.lower() for m in loop.log.messages)

    def test_not_enough_cash_rejected(self):
        loop = _make_loop()
        loop.state.players[0].ready_cash = 50
        loop.input.choose_investment.return_value = (1, 100)

        init = InitInvestEvent(player_id=0, investable_shops=[{"square_id": 1, "max_capital": 500}])
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        assert loop.pipeline.is_empty
        assert any("cash" in m.lower() for m in loop.log.messages)

    def test_stock_value_can_cover_investment(self):
        loop = _make_loop()
        loop.state.players[0].ready_cash = 50
        loop.state.players[0].owned_stock = {0: 10}
        loop.input.choose_investment.return_value = (1, 100)

        init = InitInvestEvent(player_id=0, investable_shops=[{"square_id": 1, "max_capital": 500}])
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        queued = list(loop.pipeline._queue)
        assert len(queued) == 1
        assert isinstance(queued[0], InvestInShopEvent)
        assert queued[0].amount == 100


class TestInitBuyStock:
    def test_valid_buy_enqueues_event(self):
        loop = _make_loop()
        loop.input.choose_stock_buy.return_value = (0, 1)

        init = InitBuyStockEvent(player_id=0)
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        queued = list(loop.pipeline._queue)
        assert len(queued) == 1
        assert isinstance(queued[0], BuyStockEvent)
        assert queued[0].district_id == 0
        assert queued[0].quantity == 1

    def test_decline_does_nothing(self):
        loop = _make_loop()
        loop.input.choose_stock_buy.return_value = None

        init = InitBuyStockEvent(player_id=0)
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        assert loop.pipeline.is_empty


class TestInitSellStock:
    def test_valid_sell_enqueues_event(self):
        loop = _make_loop()
        loop.state.players[0].owned_stock[0] = 5
        loop.input.choose_stock_sell.return_value = (0, 2)

        init = InitSellStockEvent(player_id=0)
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        queued = list(loop.pipeline._queue)
        assert len(queued) == 1
        assert isinstance(queued[0], SellStockEvent)
        assert queued[0].quantity == 2

    def test_sell_more_than_held_rejected(self):
        loop = _make_loop()
        loop.state.players[0].owned_stock[0] = 1
        loop.input.choose_stock_sell.return_value = (0, 5)

        init = InitSellStockEvent(player_id=0)
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        assert loop.pipeline.is_empty


class TestInitRenovate:
    def test_valid_renovation_enqueues_event(self):
        loop = _make_loop()
        loop.input.choose_renovation.return_value = "SHOP"

        init = InitRenovateEvent(player_id=0, square_id=5, options=["SHOP", "VP_CHECKPOINT"])
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        queued = list(loop.pipeline._queue)
        assert len(queued) == 1
        assert isinstance(queued[0], RenovatePropertyEvent)
        assert queued[0].new_type == "SHOP"

    def test_no_options_does_nothing(self):
        loop = _make_loop()
        init = InitRenovateEvent(player_id=0, square_id=5, options=[])
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        assert loop.pipeline.is_empty

    def test_decline_does_nothing(self):
        loop = _make_loop()
        loop.input.choose_renovation.return_value = None

        init = InitRenovateEvent(player_id=0, square_id=5, options=["SHOP"])
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        assert loop.pipeline.is_empty

    def test_invalid_type_rejected(self):
        loop = _make_loop()
        loop.input.choose_renovation.return_value = "INVALID"

        init = InitRenovateEvent(player_id=0, square_id=5, options=["SHOP"])
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        assert loop.pipeline.is_empty
        assert any("Invalid" in m for m in loop.log.messages)


class TestInitCannon:
    def test_valid_target_enqueues_warp(self):
        loop = _make_loop()
        loop.state.players[1].position = 5
        loop.input.choose_cannon_target.return_value = 1

        targets = [{"player_id": 1}]
        init = InitCannonEvent(player_id=0, targets=targets)
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        queued = list(loop.pipeline._queue)
        assert len(queued) == 1
        assert isinstance(queued[0], WarpEvent)
        assert queued[0].target_square_id == 5
        assert queued[0].voluntary is False

    def test_target_on_suit_square_collects_suit(self):
        from road_to_riches.events.game_events import CollectSuitEvent

        loop = _make_loop()
        loop.state.players[1].position = 3  # SUIT square (SPADE)
        loop.input.choose_cannon_target.return_value = 1

        init = InitCannonEvent(player_id=0, targets=[{"player_id": 1}])
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        queued = list(loop.pipeline._queue)
        assert len(queued) == 2
        assert isinstance(queued[0], WarpEvent)
        assert queued[0].voluntary is False
        assert isinstance(queued[1], CollectSuitEvent)
        assert queued[1].suit == "SPADE"

    def test_target_on_bank_runs_stock_pass_action_without_promotion(self):
        loop = _make_loop()
        loop.state.players[0].position = 5
        loop.state.players[1].position = 0  # BANK
        loop.input.choose_cannon_target.return_value = 1

        loop._handle_init_cannon(InitCannonEvent(player_id=0, targets=[{"player_id": 1}]))

        warp = loop.pipeline.process_next(loop.state)
        assert isinstance(warp, WarpEvent)
        loop._dispatch(warp)
        assert loop.state.players[0].position == 0

        bank_pass = loop.pipeline.process_next(loop.state)
        assert isinstance(bank_pass, PassActionEvent)
        loop._dispatch(bank_pass)

        queued = list(loop.pipeline._queue)
        assert len(queued) == 1
        assert isinstance(queued[0], InitBuyStockEvent)

    def test_target_on_bank_promotes_before_stock_when_eligible(self):
        from road_to_riches.events.game_events import PromotionEvent
        from road_to_riches.models.suit import Suit

        loop = _make_loop()
        loop.state.players[0].position = 5
        loop.state.players[0].suits = {
            Suit.SPADE: 1,
            Suit.HEART: 1,
            Suit.DIAMOND: 1,
            Suit.CLUB: 1,
        }
        loop.state.players[1].position = 0  # BANK
        loop.input.choose_cannon_target.return_value = 1

        loop._handle_init_cannon(InitCannonEvent(player_id=0, targets=[{"player_id": 1}]))
        warp = loop.pipeline.process_next(loop.state)
        assert isinstance(warp, WarpEvent)
        loop._dispatch(warp)
        bank_pass = loop.pipeline.process_next(loop.state)
        assert isinstance(bank_pass, PassActionEvent)
        loop._dispatch(bank_pass)

        queued = list(loop.pipeline._queue)
        assert len(queued) == 2
        assert isinstance(queued[0], PromotionEvent)
        assert isinstance(queued[1], InitBuyStockEvent)

    def test_no_targets_does_nothing(self):
        loop = _make_loop()
        init = InitCannonEvent(player_id=0, targets=[])
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        assert loop.pipeline.is_empty

    def test_invalid_target_rejected(self):
        loop = _make_loop()
        loop.input.choose_cannon_target.return_value = 99

        init = InitCannonEvent(player_id=0, targets=[{"player_id": 1}])
        loop.pipeline.enqueue(init)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(init)

        assert loop.pipeline.is_empty
        assert any("Invalid" in m for m in loop.log.messages)


# ===========================================================================
# Stock validation
# ===========================================================================


class TestStockValidation:
    def test_buy_invalid_quantity(self):
        loop = _make_loop()
        assert not loop._validate_stock_buy(0, 0, 0)
        assert not loop._validate_stock_buy(0, 0, -1)

    def test_buy_invalid_district(self):
        loop = _make_loop()
        assert not loop._validate_stock_buy(0, 999, 1)

    def test_buy_not_enough_cash(self):
        loop = _make_loop()
        loop.state.players[0].ready_cash = 1
        assert not loop._validate_stock_buy(0, 0, 100)

    def test_buy_rejects_more_than_99_in_one_opportunity(self):
        loop = _make_loop()
        loop.state.players[0].ready_cash = 9999
        assert not loop._validate_stock_buy(0, 0, 100)

    def test_buy_allows_holdings_above_99(self):
        loop = _make_loop()
        loop.state.players[0].ready_cash = 9999
        loop.state.players[0].owned_stock[0] = 99
        assert loop._validate_stock_buy(0, 0, 99)

    def test_sell_invalid_quantity(self):
        loop = _make_loop()
        assert not loop._validate_stock_sell(0, 0, 0)

    def test_sell_invalid_district(self):
        loop = _make_loop()
        assert not loop._validate_stock_sell(0, 999, 1)

    def test_sell_more_than_held(self):
        loop = _make_loop()
        loop.state.players[0].owned_stock[0] = 2
        assert not loop._validate_stock_sell(0, 0, 5)

    def test_valid_buy(self):
        loop = _make_loop()
        assert loop._validate_stock_buy(0, 0, 1)

    def test_valid_sell(self):
        loop = _make_loop()
        loop.state.players[0].owned_stock[0] = 5
        assert loop._validate_stock_sell(0, 0, 3)


# ===========================================================================
# Game over
# ===========================================================================


class TestGameOver:
    def test_game_over_check_sets_flags(self):
        loop = _make_loop()
        # Bankrupt enough players to trigger game over
        for p in loop.state.players[1:]:
            p.bankrupt = True

        go = GameOverCheckEvent()
        loop.pipeline.enqueue(go)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(go)

        assert loop.game_over is True
        assert loop.winner == 0  # last standing player

    def test_game_over_check_no_winner(self):
        loop = _make_loop()
        # No bankruptcies
        go = GameOverCheckEvent()
        loop.pipeline.enqueue(go)
        loop.pipeline.process_next(loop.state)
        loop._dispatch(go)

        assert loop.game_over is False


# ===========================================================================
# Liquidation
# ===========================================================================


class TestLiquidation:
    def test_liquidation_sells_shop(self):
        loop = _make_loop()
        p = loop.state.players[0]
        p.ready_cash = -100
        # Give player a shop to sell
        sq = loop.state.board.squares[1]
        sq.property_owner = 0
        sq.shop_current_value = 200
        p.owned_properties.append(1)

        loop.input.choose_liquidation.return_value = ("shop", 1, 0)
        loop.input.choose_auction_bid.return_value = None

        loop._handle_liquidation_phase(0)

        # Player should have sold the shop and have positive cash
        assert p.ready_cash > 0
        loop.input.choose_liquidation.assert_called()

    def test_liquidation_sells_stock(self):
        loop = _make_loop()
        p = loop.state.players[0]
        p.ready_cash = -100
        p.owned_stock[0] = 5

        loop.input.choose_liquidation.return_value = ("stock", 0, 5)

        loop._handle_liquidation_phase(0)

        assert p.ready_cash > 0 or p.owned_stock.get(0, 0) == 0

    def test_liquidation_skipped_when_cash_nonnegative(self):
        loop = _make_loop()
        loop.state.players[0].ready_cash = 10

        loop._handle_liquidation_phase(0)

        loop.input.choose_liquidation.assert_not_called()

    def test_sold_shop_is_auctioned_to_highest_bidder(self):
        loop = _make_loop()
        p0 = loop.state.players[0]
        p1 = loop.state.players[1]
        p0.ready_cash = -100
        sq = loop.state.board.squares[1]
        sq.property_owner = 0
        sq.shop_current_value = 200
        p0.owned_properties.append(1)
        p1_cash_before = p1.ready_cash

        loop.input.choose_liquidation.return_value = ("shop", 1, 0)
        # p1 bids the 200 shop value; p2 and p3 pass
        loop.input.choose_auction_bid.side_effect = [200, None, None]

        loop._handle_liquidation_phase(0)

        assert sq.property_owner == 1
        assert 1 in p1.owned_properties
        assert p1.ready_cash == p1_cash_before - 200
        # Liquidating player only got the 75% — auction proceeds go to bank.
        assert p0.ready_cash == -100 + int(200 * 0.75)

    def test_sold_shop_with_no_bids_stays_unowned(self):
        loop = _make_loop()
        p0 = loop.state.players[0]
        p0.ready_cash = -100
        sq = loop.state.board.squares[1]
        sq.property_owner = 0
        sq.shop_current_value = 200
        p0.owned_properties.append(1)

        loop.input.choose_liquidation.return_value = ("shop", 1, 0)
        loop.input.choose_auction_bid.return_value = None

        loop._handle_liquidation_phase(0)

        assert sq.property_owner is None
        assert p0.ready_cash == -100 + int(200 * 0.75)

    def test_stock_sale_respects_chosen_quantity(self):
        loop = _make_loop()
        p = loop.state.players[0]
        p.ready_cash = -10
        p.owned_stock[0] = 10
        price = loop.state.stock.get_price(0).current_price

        loop.input.choose_liquidation.return_value = ("stock", 0, 3)

        loop._handle_liquidation_phase(0)

        # Only 3 shares sold → 7 remaining (unless further calls needed).
        # The mock returns the same value every call, so if still negative
        # another 3 would be sold. Pick price high enough to guarantee one call:
        if p.ready_cash >= 0:
            assert p.owned_stock.get(0, 0) == 7
            assert p.ready_cash == -10 + 3 * price

    def test_bankruptcy_case_sells_everything_then_auctions(self):
        loop = _make_loop()
        p0 = loop.state.players[0]
        p0.ready_cash = -10_000  # way more than any single shop's 75% covers
        sq = loop.state.board.squares[1]
        sq.property_owner = 0
        sq.shop_current_value = 200
        p0.owned_properties.append(1)

        loop.input.choose_liquidation.return_value = ("shop", 1, 0)
        loop.input.choose_auction_bid.return_value = None

        loop._handle_liquidation_phase(0)

        # Player sold everything, still has negative cash → bankruptcy is the
        # responsibility of BankruptcyCheckEvent (not tested here).
        assert p0.owned_properties == []
        assert p0.ready_cash < 0
        # Sold shop was auctioned — handler called choose_auction_bid.
        loop.input.choose_auction_bid.assert_called()

    def test_end_turn_enqueues_liquidation_before_bankruptcy_check(self):
        """EndTurnEvent.execute() must return LiquidationPhase as the first follow-up."""
        from road_to_riches.engine.bankruptcy import LiquidationPhaseEvent

        follow_ups = EndTurnEvent(player_id=0).execute(_make_game()[0])
        assert isinstance(follow_ups[0], LiquidationPhaseEvent)
        assert isinstance(follow_ups[1], BankruptcyCheckEvent)


# ===========================================================================
# Full turn integration
# ===========================================================================


class TestFullTurn:
    def test_simple_roll_move_stop_cycle(self):
        """Test a complete turn: roll → move → stop → end turn → next player.

        Uses _drain_pipeline with a limit. The second TurnEvent (player 1) will
        re-enqueue endlessly, but drain stops after max_events.
        """
        loop = _make_loop(num_players=2)

        # Player 0 at bank (sq 0), came from sq 17
        p = loop.state.players[0]
        p.position = 0
        p.from_square = 17

        # Configure mock: roll, pick first available path, confirm stop
        loop.input.choose_pre_roll_action.return_value = "roll_1"
        loop.input.choose_path.return_value = 1  # sq 0 → sq 1
        loop.input.confirm_stop.return_value = True

        # Seed with TurnEvent
        loop.pipeline.enqueue(TurnEvent(player_id=0))

        # Drain — the limit prevents runaway from player 1's turn
        events = _drain_pipeline(loop, max_events=30)
        types = _event_types(events)

        # Should have the full lifecycle for player 0
        assert TurnEvent in types
        assert RollEvent in types
        assert WillMoveEvent in types
        assert MoveEvent in types
        assert StopActionEvent in types
        assert EndTurnEvent in types
        assert BankruptcyCheckEvent in types
        assert AdvanceTurnEvent in types
        # AdvanceTurnEvent should produce a TurnEvent for player 1
        assert any(isinstance(e, TurnEvent) and e.player_id == 1 for e in events)


# ===========================================================================
# WarpEvent voluntary follow-ups
# ===========================================================================


class TestWarpEventVoluntary:
    def test_involuntary_warp_no_followups(self):
        loop = _make_loop()
        warp = WarpEvent(player_id=0, target_square_id=3)
        loop.pipeline.enqueue(warp)
        loop.pipeline.process_next(loop.state)

        assert loop.state.players[0].position == 3
        assert loop.pipeline.is_empty

    def test_voluntary_warp_enqueues_pass_then_stop(self):
        loop = _make_loop()
        warp = WarpEvent(player_id=0, target_square_id=3, voluntary=True)
        loop.pipeline.enqueue(warp)
        loop.pipeline.process_next(loop.state)

        assert loop.state.players[0].position == 3
        queued = list(loop.pipeline._queue)
        assert len(queued) == 2
        assert isinstance(queued[0], PassActionEvent)
        assert queued[0].square_id == 3
        assert isinstance(queued[1], StopActionEvent)
        assert queued[1].square_id == 3

    def test_execute_event_logs_via_log_message(self):
        """Events processed via _execute_event must be logged (regression: PromotionEvent)."""
        from road_to_riches.events.game_events import PromotionEvent
        from road_to_riches.models.suit import Suit

        loop = _make_loop(num_players=2)
        loop.state.players[0].suits = {
            Suit.SPADE: 1,
            Suit.HEART: 1,
            Suit.DIAMOND: 1,
            Suit.CLUB: 1,
        }
        loop._execute_event(PromotionEvent(player_id=0))

        assert any("promoted" in m for m in loop.log.messages)
        request = loop.input.present.call_args.args[1]
        assert request.presentation_type == "promotion_completed"
        assert request.player_id == 0
        assert request.data == {
                "player_id": 0,
                "previous_level": 1,
                "next_level": 2,
                "base_bonus": 250,
                "level_bonus": 150,
                "shop_bonus": 0,
                "comeback_bonus": 0,
                "total_bonus": 400,
                "ready_cash_after": 1900,
            }
        assert any(
            isinstance(entry.event, PresentationBarrierEvent)
            and entry.event.request_id == request.request_id
            for entry in loop.pipeline.history
        )

    def test_promotion_barrier_blocks_later_pipeline_events(self):
        from road_to_riches.events.game_events import PromotionEvent, TransferCashEvent
        from road_to_riches.models.suit import Suit

        loop = _make_loop(num_players=2)
        loop.state.players[0].suits = {
            Suit.SPADE: 1,
            Suit.HEART: 1,
            Suit.DIAMOND: 1,
            Suit.CLUB: 1,
        }
        presentation_started = threading.Event()
        presentation_released = threading.Event()

        def wait_for_ack(state, request):
            presentation_started.set()
            presentation_released.wait(timeout=2)

        loop.input.present.side_effect = wait_for_ack
        loop.pipeline.enqueue(PromotionEvent(player_id=0))
        loop.pipeline.enqueue(TransferCashEvent(from_player_id=None, to_player_id=0, amount=1))

        def process_events() -> None:
            for _ in range(2):
                event = loop.pipeline.process_next(loop.state)
                assert event is not None
                loop._dispatch(event)

        worker = threading.Thread(target=process_events)
        worker.start()
        assert presentation_started.wait(timeout=1)

        assert loop.state.players[0].ready_cash == 1900
        assert loop.pipeline.pending == 1

        presentation_released.set()
        worker.join(timeout=2)

        assert not worker.is_alive()
        assert loop.state.players[0].ready_cash == 1901

    def test_rent_payment_opens_payer_owned_presentation(self):
        loop = _make_loop(num_players=3)
        shop = loop.state.board.squares[1]
        shop.property_owner = 1
        loop.state.players[1].owned_properties.append(1)
        loop.state.players[2].owned_stock = {0: 10}

        rent_event = loop._execute_event(PayRentEvent(payer_id=0, owner_id=1, square_id=1))

        request = loop.input.present.call_args.args[1]
        assert request.presentation_type == "rent_payment"
        assert request.player_id == 0
        assert request.data == {
            "payer_id": 0,
            "owner_id": 1,
            "square_id": 1,
            "district_id": 0,
            "rent_amount": rent_event.get_result(),
            "rent_cash": {
                0: 1500 - rent_event.get_result(),
                1: 1500 + rent_event.get_result(),
                2: 1500,
            },
            "dividends": [
                {"player_id": 2, "amount": int(rent_event.get_result() * 0.2)}
            ],
            "commissions": [],
        }
        assert any(
            isinstance(entry.event, PresentationBarrierEvent)
            and entry.event.presentation_type == "rent_payment"
            for entry in loop.pipeline.history
        )

    def test_voluntary_warp_to_suit_collects_suit_via_pass_handler(self):
        """Voluntary warp to a SUIT square: PassActionEvent enqueues CollectSuitEvent."""
        from road_to_riches.events.game_events import CollectSuitEvent

        loop = _make_loop()
        warp = WarpEvent(player_id=0, target_square_id=3, voluntary=True)  # SPADE
        loop.pipeline.enqueue(warp)
        # Process WarpEvent — enqueues PassActionEvent + StopActionEvent
        loop.pipeline.process_next(loop.state)
        # Process PassActionEvent + dispatch its handler
        pass_evt = loop.pipeline.process_next(loop.state)
        loop._dispatch(pass_evt)

        queued_types = [type(e) for e in loop.pipeline._queue]
        assert CollectSuitEvent in queued_types
        assert StopActionEvent in queued_types
