"""Core game loop that orchestrates the event pipeline and player input.

The GameLoop drives all game flow through the EventPipeline. Every state
mutation is an event that gets enqueued, executed, and logged. Player
decisions are collected through a PlayerInput interface that can be
implemented by any frontend (TUI, GUI, AI agent, network client).

The turn lifecycle is fully event-driven per design/technical.md:
  TurnEvent → RollEvent → WillMoveEvent ↔ MoveEvent/PassActionEvent
  → StopActionEvent → EndTurnEvent → TurnEvent (next player)
"""

from __future__ import annotations

import random
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Callable

from road_to_riches.board.loader import load_board
from road_to_riches.engine.affordability import can_cover_with_cash_and_stock
from road_to_riches.engine.bankruptcy import (
    LiquidationAuctionSellEvent,
    LiquidationPhaseEvent,
    SellShopToBankEvent,
    VictoryEvent,
    get_liquidation_options,
    needs_liquidation,
)
from road_to_riches.engine.diagnostic_log import DiagnosticLog, DiagnosticPlayerInput
from road_to_riches.engine.property import count_district_shops, current_rent, max_capital
from road_to_riches.engine.square_handler import PlayerAction
from road_to_riches.engine.statuses import get_rent_modifier, is_shop_closed
from road_to_riches.events.event import GameEvent
from road_to_riches.events.game_events import (
    AuctionSellEvent,
    BuyShopEvent,
    BuyStockEvent,
    BuyVacantPlotEvent,
    ClaimVentureCellEvent,
    ClearDirectionLockEvent,
    CollectSuitEvent,
    ForcedBuyoutEvent,
    InvestInShopEvent,
    PayRentEvent,
    PresentationBarrierEvent,
    PromotionEvent,
    RenovatePropertyEvent,
    SellStockEvent,
    TransferCashEvent,
    WarpEvent,
)
from road_to_riches.events.pipeline import EventPipeline
from road_to_riches.events.script_commands import (
    ChooseSquare,
    Decision,
    Message,
    ScriptCommand,
)
from road_to_riches.events.script_runner import load_script_generator
from road_to_riches.events.turn_events import (
    AdvanceTurnEvent,
    EndTurnEvent,
    GameOverCheckEvent,
    InitAuctionEvent,
    InitBuyShopEvent,
    InitBuyShopOfferEvent,
    InitBuyStockEvent,
    InitBuyVacantPlotEvent,
    InitCannonEvent,
    InitForcedBuyoutEvent,
    InitInvestEvent,
    InitRenovateEvent,
    InitSellShopOfferEvent,
    InitSellStockEvent,
    InitTradeShopEvent,
    MoveEvent,
    MoveSnapshot,
    MoveStep,
    PassActionEvent,
    RollAgainEvent,
    RollEvent,
    RollForEventEvent,
    StopActionEvent,
    TurnEvent,
    VentureCardEvent,
    WillMoveEvent,
)
from road_to_riches.models.game_state import GameState
from road_to_riches.models.player_state import PlayerState
from road_to_riches.models.square_type import SquareType
from road_to_riches.paths import resolve_resource_path
from road_to_riches.protocol import PresentationRequest


@dataclass
class GameConfig:
    board_path: str
    num_players: int = 4
    venture_script: str = "scripts/venture_placeholder.py"
    cards_dir: str = "cards"
    diagnostic_log_path: str | None = None
    starting_player_index: int | None = None


class GameLog:
    """Accumulates log messages for the current action. Frontends read and display these.

    Also tracks total flushed message count so the undo system can compute
    how many client-side messages to retract when a move is undone.
    """

    def __init__(self, on_message: Callable[[str], None] | None = None) -> None:
        self.messages: list[str] = []
        self._flushed_count: int = 0
        self._on_message = on_message

    def log(self, msg: str) -> None:
        self.messages.append(msg)
        if self._on_message is not None:
            self._on_message(msg)

    def clear(self) -> None:
        self._flushed_count += len(self.messages)
        self.messages.clear()

    @property
    def total_count(self) -> int:
        """Total messages ever produced (flushed + still in buffer)."""
        return self._flushed_count + len(self.messages)


class PlayerInput(ABC):
    """Abstract interface for collecting player decisions."""

    @abstractmethod
    def choose_pre_roll_action(self, state: GameState, player_id: int, log: GameLog) -> str:
        """Pre-roll menu. Return one of: 'roll', 'sell_stock', 'auction', 'buy_shop',
        'sell_shop', 'trade', 'info'."""

    @abstractmethod
    def choose_path(
        self,
        state: GameState,
        player_id: int,
        choices: list[int],
        remaining: int,
        can_undo: bool,
        log: GameLog,
    ) -> int | str:
        """Choose which square to move to. Return a square_id or 'undo'."""

    @abstractmethod
    def confirm_stop(
        self,
        state: GameState,
        player_id: int,
        square_id: int,
        can_undo: bool,
        log: GameLog,
    ) -> bool:
        """Confirm stopping on this square. Return True to stop, False to undo."""

    @abstractmethod
    def choose_buy_shop(
        self, state: GameState, player_id: int, square_id: int, cost: int, log: GameLog
    ) -> bool:
        """Decide whether to buy an unowned shop."""

    @abstractmethod
    def choose_investment(
        self, state: GameState, player_id: int, investable: list[dict], log: GameLog
    ) -> tuple[int, int] | None:
        """Choose a shop to invest in and how much. Return (square_id, amount) or None."""

    @abstractmethod
    def choose_stock_buy(
        self, state: GameState, player_id: int, log: GameLog
    ) -> tuple[int, int] | None:
        """Choose a district and quantity of stock to buy. Return (district_id, qty) or None."""

    @abstractmethod
    def choose_stock_sell(
        self, state: GameState, player_id: int, log: GameLog
    ) -> tuple[int, int] | None:
        """Choose a district and quantity of stock to sell. Return (district_id, qty) or None."""

    @abstractmethod
    def choose_cannon_target(
        self, state: GameState, player_id: int, targets: list[dict], log: GameLog
    ) -> int:
        """Choose a player to warp to via cannon. Return target player_id."""

    @abstractmethod
    def choose_vacant_plot_type(
        self, state: GameState, player_id: int, square_id: int, options: list[str], log: GameLog
    ) -> str:
        """Choose what to build on a vacant plot. Return type string."""

    @abstractmethod
    def choose_forced_buyout(
        self, state: GameState, player_id: int, square_id: int, cost: int, log: GameLog
    ) -> bool:
        """After paying rent, choose whether to force-buy the shop."""

    @abstractmethod
    def choose_auction_bid(
        self, state: GameState, player_id: int, square_id: int, min_bid: int, log: GameLog
    ) -> int | None:
        """Bid on an auctioned shop. Return bid amount or None to pass."""

    @abstractmethod
    def choose_shop_to_auction(self, state: GameState, player_id: int, log: GameLog) -> int | None:
        """Choose one of your shops to auction. Return square_id or None."""

    @abstractmethod
    def choose_shop_to_buy(
        self, state: GameState, player_id: int, log: GameLog
    ) -> tuple[int, int, int] | None:
        """Choose a shop to buy from another player.

        Return (target_player_id, square_id, offer_price) or None.
        """

    @abstractmethod
    def choose_shop_to_sell(
        self, state: GameState, player_id: int, log: GameLog
    ) -> tuple[int, int, int] | None:
        """Choose a shop to sell to another player.

        Return (target_player_id, square_id, asking_price) or None.
        """

    @abstractmethod
    def choose_accept_offer(
        self, state: GameState, player_id: int, offer: dict, log: GameLog
    ) -> str:
        """Accept, reject, or counter an offer. Return 'accept', 'reject', or 'counter'.

        For counter, the new price should be in the offer dict afterward.
        """

    @abstractmethod
    def choose_counter_price(
        self,
        state: GameState,
        player_id: int,
        original_price: int,
        log: GameLog,
        offer: dict | None = None,
    ) -> int:
        """Choose a counter-offer price, with the originating offer when available."""

    @abstractmethod
    def choose_renovation(
        self, state: GameState, player_id: int, square_id: int, options: list[str], log: GameLog
    ) -> str | None:
        """Choose whether to renovate a VP property and what type. Return new type or None."""

    @abstractmethod
    def choose_trade(self, state: GameState, player_id: int, log: GameLog) -> dict | None:
        """Propose a multi-shop trade.

        Return dict with keys: target_player_id, offer_shops (list of sq_ids),
        request_shops (list of sq_ids), gold_offer (int, positive = giving gold),
        or None to cancel.
        """

    @abstractmethod
    def choose_liquidation(
        self, state: GameState, player_id: int, options: dict, log: GameLog
    ) -> tuple[str, int, int]:
        """Forced to sell assets.

        Return ('shop', square_id, 0) to liquidate a shop (quantity ignored)
        or ('stock', district_id, quantity) to sell that many shares of
        district stock.
        """

    @abstractmethod
    def choose_script_decision(
        self,
        state: GameState,
        player_id: int,
        prompt: str,
        options: dict[str, Any],
        log: GameLog,
    ) -> Any:
        """Choose from options presented by a venture card script.

        options: dict mapping display label -> return value.
        Returns the value associated with the chosen label.
        """

    @abstractmethod
    def choose_any_square(
        self,
        state: GameState,
        player_id: int,
        prompt: str,
        log: GameLog,
    ) -> int:
        """Choose any square on the board. Returns square_id."""

    @abstractmethod
    def choose_venture_cell(
        self,
        state: GameState,
        player_id: int,
        log: GameLog,
    ) -> tuple[int, int]:
        """Choose a cell on the 8x8 venture grid. Returns (row, col)."""

    @abstractmethod
    def notify(self, state: GameState, log: GameLog) -> None:
        """Display accumulated log messages to the player."""

    def notify_dice(
        self,
        value: int,
        remaining: int,
        *,
        purpose: str = "movement",
        animate: bool = False,
    ) -> None:
        """Notify the UI of dice roll / remaining moves. Override if needed."""

    def notify_ui(self, notification_type: str, data: dict[str, Any] | None = None) -> None:
        """Notify the UI about semantic, non-log presentation metadata.

        The backend owns the game facts, not client timing. Do not include
        animation durations, delays, or other client pacing instructions here.
        """

    def present(self, state: GameState, request: PresentationRequest) -> None:
        """Block for a semantic presentation acknowledgment when supported.

        Headless/direct inputs may accept immediately. Interactive inputs
        override this method and return only after the owning player has
        acknowledged the request.
        """

    def retract_log(self, count: int) -> None:
        """Remove the last *count* messages from the client's log display.

        Called when the player undoes a move — the messages generated by the
        undone step(s) should be silently removed rather than kept with an
        'undone' annotation. Default is a no-op for backends that don't
        support retraction.
        """


class GameLoop:
    """Central game orchestrator. Drives everything through the event pipeline.

    The main loop pops lifecycle events one at a time. Interactive events
    (TurnEvent, WillMoveEvent, PassActionEvent, StopActionEvent) are handled
    by calling PlayerInput methods and enqueuing follow-up events.
    Non-interactive events (RollEvent, MoveEvent, EndTurnEvent) are fully
    resolved by their execute() method.
    """

    def __init__(
        self,
        config: GameConfig,
        player_input: PlayerInput,
        saved_state: GameState | None = None,
        *,
        shop_purchase_presentations: bool = False,
    ) -> None:
        self.config = config
        self._shop_purchase_presentations = shop_purchase_presentations
        if saved_state is not None:
            self.state = saved_state
        else:
            board, stock = load_board(config.board_path)
            players = [
                PlayerState(
                    player_id=i,
                    position=0,
                    ready_cash=board.starting_cash,
                )
                for i in range(config.num_players)
            ]
            self.state = GameState(board=board, stock=stock, players=players)
            self.state.current_player_index = self._choose_starting_player_index()

        # Build venture deck if not already present (e.g., from save)
        if self.state.venture_deck is None:
            self._init_venture_deck()
        self.pipeline = EventPipeline()
        self.diagnostic_log = (
            DiagnosticLog(config.diagnostic_log_path) if config.diagnostic_log_path else None
        )
        self.input = (
            DiagnosticPlayerInput(player_input, self.diagnostic_log)
            if self.diagnostic_log is not None
            else player_input
        )
        self.log = GameLog(self._record_diagnostic_message)
        # Undo support: snapshot stack + log checkpoints
        self._move_snapshots: list[MoveSnapshot] = []
        self._move_log_checkpoints: list[int] = []
        self._path_taken: list[MoveStep] = []
        # Track current dice roll for UI
        self._current_dice_roll: int = 0
        # Track which player's turn header has been logged (to avoid repeats on TURN re-enqueue)
        self._turn_player_id: int | None = None
        self.game_over = False
        self.winner: int | None = None

    def _choose_starting_player_index(self) -> int:
        """Choose the first player for a newly initialized game."""
        if self.config.starting_player_index is not None:
            if not 0 <= self.config.starting_player_index < self.config.num_players:
                raise ValueError("starting_player_index must reference an existing player")
            return self.config.starting_player_index
        return random.randrange(self.config.num_players)

    def _init_venture_deck(self) -> None:
        """Build the venture deck from the cards directory and board config."""
        import json

        from road_to_riches.models.venture_deck import build_deck, load_cards_from_directory

        cards = load_cards_from_directory(resolve_resource_path(self.config.cards_dir))
        if not cards:
            return  # no cards available, venture_deck stays None

        # Check board JSON for optional deck composition
        deck_composition = None
        try:
            with open(resolve_resource_path(self.config.board_path)) as f:
                board_data = json.load(f)
            deck_composition = board_data.get("venture_deck")
        except (OSError, json.JSONDecodeError):
            pass

        self.state.venture_deck = build_deck(cards, deck_composition)

    # ------------------------------------------------------------------
    # Main event loop
    # ------------------------------------------------------------------

    def run(self) -> int | None:
        """Run the game to completion. Returns the winner's player_id or None."""
        if self.diagnostic_log is not None:
            self.diagnostic_log.record_game_start(self.state, self.config)
        self.log.log("Game started!")
        self.input.notify(self.state, self.log)

        # Seed the queue with the first turn
        self.pipeline.enqueue(TurnEvent(player_id=self.state.current_player.player_id))

        while not self.game_over:
            event = self.pipeline.process_next(self.state)
            if event is None:
                break
            self._dispatch(event)
            msg = self._log_event(event)
            self._record_diagnostic_event(event, msg)

        if self.diagnostic_log is not None:
            self.diagnostic_log.record_game_over(self.state, self.winner)
        return self.winner

    def _log_event(self, event: GameEvent) -> str | None:
        """Emit an event's log_message() and notify clients, if any."""
        msg = event.log_message()
        if msg is not None:
            self.log.log(msg)
            self.input.notify(self.state, self.log)
        return msg

    def _dispatch(self, event: GameEvent) -> None:
        """Route an event to its handler after execute() has been called.

        Every event flows through this method. Lifecycle events do I/O and
        enqueue follow-ups. Leaf mutation events log their results. Events
        with no handler are silently accepted.
        """
        match event:
            # Lifecycle events (interactive, enqueue follow-ups).
            case TurnEvent():
                self._handle_turn(event)
            case RollEvent():
                self._handle_roll(event)
            case WillMoveEvent():
                self._handle_will_move(event)
            case MoveEvent():
                self._handle_move(event)
            case PassActionEvent():
                self._handle_pass_action(event)
            case StopActionEvent():
                self._handle_stop_action(event)
            case LiquidationPhaseEvent():
                self._handle_liquidation_phase(event.player_id)
            case GameOverCheckEvent():
                self._handle_game_over_check(event)
            case AdvanceTurnEvent():
                self.input.notify(self.state, self.log)  # flush logs before next turn

            # Init events (interactive, enqueue mutations).
            case InitBuyShopEvent():
                self._handle_init_buy_shop(event)
            case InitBuyVacantPlotEvent():
                self._handle_init_buy_vacant_plot(event)
            case InitForcedBuyoutEvent():
                self._handle_init_forced_buyout(event)
            case InitInvestEvent():
                self._handle_init_invest(event)
            case InitBuyStockEvent():
                self._handle_init_buy_stock(event)
            case InitSellStockEvent():
                self._handle_init_sell_stock(event)
            case InitAuctionEvent():
                self._handle_auction(event)
            case InitBuyShopOfferEvent():
                self._handle_buy_negotiation(event)
            case InitSellShopOfferEvent():
                self._handle_sell_negotiation(event)
            case InitTradeShopEvent():
                self._handle_trade(event)
            case InitRenovateEvent():
                self._handle_init_renovate(event)
            case InitCannonEvent():
                self._handle_init_cannon(event)
            case VentureCardEvent():
                self._handle_venture_card_event(event)
            case RollAgainEvent():
                self._handle_roll_again(event)
            case PresentationBarrierEvent():
                self.input.present(
                    self.state,
                    PresentationRequest(
                        request_id=event.request_id,
                        presentation_type=event.presentation_type,
                        player_id=event.player_id,
                        data=event.data,
                    ),
                )

            # Leaf mutation events are otherwise handled by log_message().
            case BuyShopEvent() | ForcedBuyoutEvent() if self._shop_purchase_presentations:
                self._present_shop_purchase(event.square_id)
            case BuyStockEvent() | SellStockEvent() if self._shop_purchase_presentations:
                self._present_stock_trade(event)
            case InvestInShopEvent() if self._shop_purchase_presentations:
                if investment := event.presentation_data(self.state):
                    self._execute_event(
                        PresentationBarrierEvent(
                            player_id=event.player_id,
                            presentation_type="shop_investment",
                            data={**investment, "intro_ms": 2000, "stop_ms": 2000},
                        )
                    )
            case CollectSuitEvent() if event.get_result():
                player = self.state.get_player(event.player_id)
                # Refresh the HUD before the transient collection effect starts,
                # then identify the board source for the animation.
                self.input.notify(self.state, self.log)
                self.input.notify_ui(
                    "suit_collected",
                    {
                        "player_id": event.player_id,
                        "suit": event.suit,
                        "square_id": player.position,
                    },
                )
            case PromotionEvent():
                self._execute_event(
                    PresentationBarrierEvent(
                        player_id=event.player_id,
                        presentation_type="promotion_completed",
                        data=event.presentation_data(),
                    )
                )
            case PayRentEvent() if event.get_result() > 0:
                self._execute_event(
                    PresentationBarrierEvent(
                        player_id=event.payer_id,
                        presentation_type="rent_payment",
                        data=event.presentation_data(),
                    )
                )
            case VictoryEvent():
                # Control flow: must set game_over on the loop instance.
                self.game_over = True
                self.winner = event.player_id
            case _:
                pass
        # All other leaf events are
        # handled by the generic log_message() call in the main loop.
        # Silent leaf events (RotateSuitEvent,
        # TransferPropertyEvent, TransferCashEvent, ScriptEvent,
        # CloseShopsEvent, GainCommissionEvent, etc.) return None
        # from log_message() and produce no output.
        self._present_stock_price_changes(event)

    def _present_stock_trade(self, event: BuyStockEvent | SellStockEvent) -> None:
        """Confirm a filled order at its execution price, before turn-end settlement."""
        quantity = event.quantity if isinstance(event, BuyStockEvent) else event.get_result()
        if quantity <= 0:
            return
        player = self.state.get_player(event.player_id)
        price = self.state.stock.get_price(event.district_id).current_price
        self._execute_event(
            PresentationBarrierEvent(
                player_id=event.player_id,
                presentation_type="stock_trade",
                data={
                    "player_id": event.player_id,
                    "district_id": event.district_id,
                    "side": "buy" if isinstance(event, BuyStockEvent) else "sell",
                    "quantity": quantity,
                    "unit_price": price,
                    "total": quantity * price,
                    "shares_after": player.owned_stock.get(event.district_id, 0),
                    "cash_after": player.ready_cash,
                },
            )
        )

    def _present_shop_purchase(self, square_id: int) -> None:
        """Visit holdings gaining rent or investment room, returning to the new shop."""
        board = self.state.board
        purchased = board.squares[square_id]
        if (
            purchased.type != SquareType.SHOP
            or purchased.property_owner is None
            or purchased.property_district is None
        ):
            return
        buyer = purchased.property_owner
        district = purchased.property_district
        others = sorted(
            (
                sq
                for sq in board.squares
                if sq.type == SquareType.SHOP
                and sq.id != square_id
                and sq.property_owner == buyer
                and sq.property_district == district
            ),
            key=lambda sq: sq.id,
        )
        owned_count = len(others) + 1
        shops = []
        for shop in [*others, purchased]:
            # Both transfers change only the ownership count for these rents.
            # Value, investment and status modifiers survive the purchase.
            previous = 1 if shop is purchased else len(others)
            modifier = 0 if is_shop_closed(shop.statuses) else get_rent_modifier(shop.statuses)
            old = int(current_rent(board, shop, num_owned=previous) * modifier)
            new = int(current_rent(board, shop, num_owned=owned_count) * modifier)
            old_capital = max_capital(board, shop, num_owned=previous)
            new_capital = max_capital(board, shop, num_owned=owned_count)
            if shop is purchased or new > old or new_capital > old_capital:
                shops.append(
                    {
                        "square_id": shop.id,
                        "old_price": old,
                        "new_price": new,
                        "old_max_capital": old_capital,
                        "new_max_capital": new_capital,
                    }
                )
        self._execute_event(
            PresentationBarrierEvent(
                player_id=buyer,
                presentation_type="shop_purchase",
                data={
                    "buyer_id": buyer,
                    "square_id": square_id,
                    "district_id": district,
                    "owned_count": owned_count,
                    "district_total": count_district_shops(board, district),
                    "intro_ms": 0 if len(shops) == 1 else 1650,
                    "stop_ms": 850 if len(shops) == 1 else 2550,
                    "shops": shops,
                },
            )
        )

    def _present_stock_price_changes(self, event: GameEvent) -> None:
        """Block on one presentation for every stock price changed by *event*."""
        if not event._stock_price_changes:
            return

        event_player_id = getattr(event, "player_id", None)
        player_id = (
            event_player_id
            if isinstance(event_player_id, int)
            else self.state.current_player.player_id
        )
        for district_id, old_price, new_price in event._stock_price_changes:
            delta = new_price - old_price
            holdings = []
            for player in self.state.players:
                quantity = player.owned_stock.get(district_id, 0)
                holdings.append(
                    {
                        "player_id": player.player_id,
                        "quantity": quantity,
                        "value_change": quantity * delta,
                    }
                )
            self._execute_event(
                PresentationBarrierEvent(
                    player_id=player_id,
                    presentation_type="stock_price_changed",
                    data={
                        "player_id": player_id,
                        "district_id": district_id,
                        "old_price": old_price,
                        "new_price": new_price,
                        "delta": delta,
                        "holdings": holdings,
                        "cause_event": event.event_type,
                    },
                )
            )

    def _execute_event(self, event: GameEvent) -> GameEvent:
        """Execute a single event through the pipeline and dispatch it.

        Use this for synchronous interactive loops (pre-roll, liquidation,
        scripts) where we need the event to execute before the loop can
        continue. The event goes through the full pipeline (execute + history)
        and dispatch (logging) — it is NOT a shortcut around the event system.
        """
        self.pipeline.enqueue_front(event)
        processed = self.pipeline.process_next(self.state)
        self._dispatch(processed)
        msg = self._log_event(processed)
        self._record_diagnostic_event(processed, msg)
        return processed

    def _record_diagnostic_event(self, event: GameEvent, message: str | None) -> None:
        if self.diagnostic_log is None:
            return
        self.diagnostic_log.record_event(
            event,
            self.state,
            message=message,
            result=event.get_result(),
            queue_pending=self.pipeline.pending,
        )

    def _record_diagnostic_message(self, message: str) -> None:
        if self.diagnostic_log is not None:
            self.diagnostic_log.record_message(message, self.state)

    def _record_diagnostic_log_retract(self, count: int) -> None:
        if self.diagnostic_log is not None:
            self.diagnostic_log.record_log_retract(count, self.state)

    # ------------------------------------------------------------------
    # Lifecycle event handlers
    # ------------------------------------------------------------------

    def _handle_turn(self, event: TurnEvent) -> None:
        """Pre-roll menu: ask for one action, enqueue it + re-enqueue TURN.

        Per the spec, each pre-roll action is an Init event followed by
        a TURN re-enqueue so the player can take additional actions.
        When the player finally rolls, only the RollEvent is enqueued
        (no TURN re-enqueue).
        """
        player_id = event.player_id

        # Log turn header once per turn (not on re-enqueues).
        if player_id != self._turn_player_id:
            self._turn_player_id = player_id
            player = self.state.get_player(player_id)
            sq = self.state.board.squares[player.position]
            self.log.log(f"--- Player {player_id}'s turn ---")
            self.log.log(f"On square {sq.id} ({sq.type.value})")
            self.input.notify(self.state, self.log)

        # Clear undo state — harmless no-op on re-enqueues since
        # no movement has happened yet during pre-roll.
        self._move_snapshots.clear()
        self._move_log_checkpoints.clear()
        self._path_taken.clear()

        action = self.input.choose_pre_roll_action(self.state, player_id, self.log)

        # Map pre-roll actions to Init events
        action_events: dict[str, GameEvent] = {
            "sell_stock": InitSellStockEvent(player_id=player_id),
            "auction": InitAuctionEvent(player_id=player_id),
            "buy_shop": InitBuyShopOfferEvent(player_id=player_id),
            "sell_shop": InitSellShopOfferEvent(player_id=player_id),
            "trade": InitTradeShopEvent(player_id=player_id),
        }

        if action == "roll" or (isinstance(action, str) and action.startswith("roll_")):
            forced_roll: int | None = None
            if isinstance(action, str) and action.startswith("roll_"):
                try:
                    forced_roll = int(action.split("_", 1)[1])
                except (ValueError, IndexError):
                    pass
            self.pipeline.enqueue(RollEvent(player_id=player_id, forced_roll=forced_roll))
        elif action in action_events:
            self.pipeline.enqueue(action_events[action])
            self.pipeline.enqueue(TurnEvent(player_id=player_id))
        # else: unknown action (e.g. "info") — re-enqueue TURN to ask again
        else:
            self.pipeline.enqueue(TurnEvent(player_id=player_id))

    def _handle_roll(self, event: RollEvent) -> None:
        """After dice roll: log it.  WillMoveEvent is returned by execute()."""
        player_id = event.player_id
        roll = event.get_result()
        self._current_dice_roll = roll
        forced_tag = " (forced)" if event.forced_roll is not None else ""
        self.log.log(f"Player {player_id} rolls a {roll}!{forced_tag}")
        self.input.notify_dice(roll, roll, purpose="movement", animate=True)
        self.input.notify(self.state, self.log)

    def _handle_will_move(self, event: WillMoveEvent) -> None:
        """Movement decision point: choose path, confirm stop, or undo."""
        player_id = event.player_id
        choices = event.get_result()
        remaining = event.remaining
        can_undo = len(self._move_snapshots) > 0

        if remaining <= 0 or not choices:
            # No moves left — confirm stop or undo
            if not can_undo:
                # Auto-confirm: enqueue stop + end turn
                self._enqueue_stop_and_end(player_id, event.total_roll)
                return
            player = self.state.get_player(player_id)
            sq = self.state.board.squares[player.position]
            confirmed = self.input.confirm_stop(
                self.state,
                player_id,
                sq.id,
                can_undo,
                self.log,
            )
            if confirmed:
                self._enqueue_stop_and_end(player_id, event.total_roll)
            else:
                self._undo_move(player_id, event.total_roll)
            return

        # Player has moves remaining — choose a path
        choice = self.input.choose_path(
            self.state,
            player_id,
            choices,
            remaining,
            can_undo,
            self.log,
        )
        if choice == "undo":
            self._undo_move(player_id, event.total_roll)
            return

        if choice not in choices:
            self.log.log(f"Invalid path choice: {choice}")
            self.input.notify(self.state, self.log)
            # Re-enqueue the same WillMoveEvent to retry
            self.pipeline.enqueue_front(
                WillMoveEvent(
                    player_id=player_id,
                    total_roll=event.total_roll,
                    remaining=remaining,
                )
            )
            return

        # Valid choice — save checkpoint and enqueue move + pass + next will_move
        self._move_log_checkpoints.append(self.log.total_count)
        self._take_snapshot(player_id, remaining)

        player = self.state.get_player(player_id)
        from_sq = player.position

        # Figure out if this square is a doorway (doesn't consume a move)
        target_square = self.state.board.squares[choice]
        step_cost = 0 if target_square.type == SquareType.DOORWAY else 1
        new_remaining = remaining - step_cost

        self._path_taken.append(MoveStep(square_id=choice, from_id=from_sq))

        # Enqueue: MoveEvent → PassActionEvent → WillMoveEvent(remaining-1)
        self.pipeline.enqueue(
            MoveEvent(
                player_id=player_id,
                from_sq=from_sq,
                to_sq=choice,
                remaining=new_remaining,
            )
        )
        self.pipeline.enqueue(PassActionEvent(player_id=player_id, square_id=choice))
        self.pipeline.enqueue(
            WillMoveEvent(
                player_id=player_id,
                total_roll=event.total_roll,
                remaining=new_remaining,
            )
        )

    def _handle_move(self, event: MoveEvent) -> None:
        """After a move: log it and update dice remaining."""
        player = self.state.get_player(event.player_id)
        sq = self.state.board.squares[player.position]
        self.log.log(f"Moved to square {sq.id} ({sq.type.value}).")
        self.input.notify_dice(self._current_dice_roll, event.remaining)
        self.input.notify(self.state, self.log)

    def _handle_pass_action(self, event: PassActionEvent) -> None:
        """Process pass-through effects: enqueue auto-events and interactive actions.

        Auto-events and any interactive pass actions (bank stock buy) are
        enqueue_front'd so they execute before the WillMoveEvent already
        in the queue. Logging happens in _dispatch when each event executes.
        """
        result = event.get_result()
        if result is None:
            return

        # Build the sequence of events to insert before WillMoveEvent.
        to_insert: list[GameEvent] = list(result.auto_events)
        if PlayerAction.BUY_STOCK in result.available_actions:
            to_insert.append(InitBuyStockEvent(player_id=event.player_id))
        # Insert in reverse so they execute in original order.
        for evt in reversed(to_insert):
            self.pipeline.enqueue_front(evt)

    def _handle_stop_action(self, event: StopActionEvent) -> None:
        """Process land effects: build the full sequence of events and enqueue.

        All auto-events, Init* actions, and post-land checks are enqueued
        before the EndTurnEvent already in the queue. Logging and I/O happen
        when each event is dispatched — nothing is processed inline.
        """
        player_id = event.player_id
        result = event.get_result()
        if result is None:
            return

        player = self.state.get_player(player_id)
        landed_sq = self.state.board.squares[player.position]
        self.log.log(f"Landed on square {landed_sq.id} ({landed_sq.type.value})")
        if result.info.get("unimplemented"):
            self.log.log(
                f"[yellow]UNIMPLEMENTED: {result.info['unimplemented']} "
                f"square has no effect.[/yellow]"
            )
        self.input.notify(self.state, self.log)

        # Build the full sequence of events to insert before EndTurnEvent.
        # Order: direction-lock clear → auto_events → Init* actions → venture → victory → roll_again
        sequence: list[GameEvent] = []

        # Bank: clear direction lock via event
        if landed_sq.type == SquareType.BANK:
            sequence.append(ClearDirectionLockEvent(player_id=player_id))

        sequence.extend(result.auto_events)

        if PlayerAction.BUY_SHOP in result.available_actions:
            sequence.append(
                InitBuyShopEvent(
                    player_id=player_id,
                    square_id=result.info["square_id"],
                    cost=result.info["cost"],
                )
            )
        if PlayerAction.BUY_VACANT_PLOT in result.available_actions:
            sequence.append(
                InitBuyVacantPlotEvent(
                    player_id=player_id,
                    square_id=result.info["square_id"],
                    cost=result.info["cost"],
                    options=result.info.get("options", []),
                )
            )
        if PlayerAction.FORCED_BUYOUT in result.available_actions:
            sequence.append(
                InitForcedBuyoutEvent(
                    player_id=player_id,
                    square_id=result.info["square_id"],
                    buyout_cost=result.info["buyout_cost"],
                )
            )
        if PlayerAction.INVEST in result.available_actions:
            sequence.append(
                InitInvestEvent(
                    player_id=player_id,
                    investable_shops=result.info.get("investable_shops", []),
                )
            )
        if PlayerAction.BUY_STOCK in result.available_actions:
            sequence.append(InitBuyStockEvent(player_id=player_id))
        if PlayerAction.SELL_STOCK in result.available_actions:
            sequence.append(InitSellStockEvent(player_id=player_id))
        if PlayerAction.RENOVATE in result.available_actions:
            sequence.append(
                InitRenovateEvent(
                    player_id=player_id,
                    square_id=result.info["square_id"],
                    options=result.info.get("renovate_options", []),
                )
            )
        if PlayerAction.CHOOSE_CANNON_TARGET in result.available_actions:
            sequence.append(
                InitCannonEvent(
                    player_id=player_id,
                    targets=result.info.get("cannon_targets", []),
                )
            )
        if result.info.get("venture_card"):
            sequence.append(VentureCardEvent(player_id=player_id))
        if result.info.get("can_win"):
            sequence.append(VictoryEvent(player_id=player_id))
        if result.info.get("roll_again"):
            sequence.append(RollAgainEvent(player_id=player_id))

        # Insert entire sequence before EndTurnEvent.
        for evt in reversed(sequence):
            self.pipeline.enqueue_front(evt)

    def _handle_game_over_check(self, event: GameOverCheckEvent) -> None:
        result = event.get_result()
        if result["game_over"]:
            self.game_over = True
            self.winner = result["winner"]

    # ------------------------------------------------------------------
    # Movement helpers
    # ------------------------------------------------------------------

    def _enqueue_stop_and_end(self, player_id: int, total_roll: int) -> None:
        """Enqueue StopActionEvent + EndTurnEvent + TurnEvent(next)."""
        player = self.state.get_player(player_id)
        self.pipeline.enqueue(StopActionEvent(player_id=player_id, square_id=player.position))
        self.pipeline.enqueue(EndTurnEvent(player_id=player_id))

    def _take_snapshot(self, player_id: int, remaining: int) -> None:
        """Create a state snapshot before a move step for undo."""
        player = self.state.get_player(player_id)

        player_snap = {
            "ready_cash": player.ready_cash,
            "suits": dict(player.suits),
            "level": player.level,
            "owned_stock": dict(player.owned_stock),
        }
        other_snaps = []
        for p in self.state.players:
            if p.player_id != player_id:
                other_snaps.append(
                    {
                        "player_id": p.player_id,
                        "ready_cash": p.ready_cash,
                    }
                )
        sq_snaps = []
        for sq in self.state.board.squares:
            sq_snaps.append(
                {
                    "id": sq.id,
                    "checkpoint_toll": sq.checkpoint_toll,
                    "suit": sq.suit,
                }
            )
        stock_snaps = []
        for price in self.state.stock.stocks:
            stock_snaps.append(
                {
                    "district_id": price.district_id,
                    "value_component": price.value_component,
                    "fluctuation_component": price.fluctuation_component,
                    "pending_fluctuation": price.pending_fluctuation,
                }
            )

        self._move_snapshots.append(
            MoveSnapshot(
                player_position=player.position,
                player_from_square=player.from_square,
                remaining_moves=remaining,
                pass_results_len=0,  # not used in new system
                state_snapshot={
                    "player": player_snap,
                    "other_players": other_snaps,
                    "squares": sq_snaps,
                    "stock_prices": stock_snaps,
                },
            )
        )

    def _undo_move(self, player_id: int, total_roll: int) -> None:
        """Undo the last move step: restore state, retract log, re-enqueue WillMoveEvent."""
        if not self._move_snapshots:
            return
        snapshot = self._move_snapshots.pop()
        if self._path_taken:
            self._path_taken.pop()

        player = self.state.get_player(player_id)
        player.position = snapshot.player_position
        player.from_square = snapshot.player_from_square

        # Restore player state
        saved_player = snapshot.state_snapshot["player"]
        player.ready_cash = saved_player["ready_cash"]
        player.suits = dict(saved_player["suits"])
        player.level = saved_player["level"]
        player.owned_stock = dict(saved_player.get("owned_stock", {}))

        # Restore other players
        for p_snap in snapshot.state_snapshot.get("other_players", []):
            other = self.state.get_player(p_snap["player_id"])
            other.ready_cash = p_snap["ready_cash"]

        # Restore board squares
        for sq_snap in snapshot.state_snapshot.get("squares", []):
            sq = self.state.board.squares[sq_snap["id"]]
            sq.checkpoint_toll = sq_snap["checkpoint_toll"]
            if sq_snap.get("suit") is not None:
                sq.suit = sq_snap["suit"]

        # Restore stock market state affected by undoable movement actions,
        # such as bank-pass stock purchases that add pending fluctuations.
        for stock_snap in snapshot.state_snapshot.get("stock_prices", []):
            price = self.state.stock.get_price(stock_snap["district_id"])
            price.value_component = stock_snap["value_component"]
            price.fluctuation_component = stock_snap["fluctuation_component"]
            price.pending_fluctuation = stock_snap["pending_fluctuation"]

        remaining = snapshot.remaining_moves

        # Retract log messages
        self._retract_move_log()

        self.input.notify_dice(self._current_dice_roll, remaining)
        self.input.notify(self.state, self.log)

        # Clear the pipeline of any queued events from the undone move
        self.pipeline.clear()

        # Re-enqueue WillMoveEvent with restored remaining
        self.pipeline.enqueue(
            WillMoveEvent(
                player_id=player_id,
                total_roll=total_roll,
                remaining=remaining,
            )
        )

    def _retract_move_log(self) -> None:
        """Pop the last move checkpoint and retract client-side log messages."""
        if self._move_log_checkpoints:
            checkpoint = self._move_log_checkpoints.pop()
            retract = self.log.total_count - checkpoint
            if retract > 0:
                self._record_diagnostic_log_retract(retract)
            unflushed = min(len(self.log.messages), retract)
            if unflushed > 0:
                del self.log.messages[-unflushed:]
                retract -= unflushed
            if retract > 0:
                self.input.retract_log(retract)

    # ------------------------------------------------------------------
    # Pass/land action helpers (largely unchanged from old game_loop)
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # Land action Init event handlers
    #
    # Each handler does I/O via PlayerInput and, if the player accepts,
    # enqueue_front's the mutation event so it executes before the next
    # Init* or EndTurnEvent. Logging happens in _dispatch when the
    # mutation event is dispatched.
    # ------------------------------------------------------------------

    def _handle_init_buy_shop(self, event: InitBuyShopEvent) -> None:
        pid, sq_id, cost = event.player_id, event.square_id, event.cost
        if self.input.choose_buy_shop(self.state, pid, sq_id, cost, self.log):
            player = self.state.get_player(pid)
            square = self.state.board.squares[sq_id]
            actual_cost = square.shop_base_value
            if square.property_owner is not None or actual_cost is None:
                self.log.log("Shop is no longer available to buy.")
                self.input.notify(self.state, self.log)
                return
            if not can_cover_with_cash_and_stock(self.state, player, actual_cost):
                self.log.log("You do not have enough cash and stock to buy this shop.")
                self.input.notify(self.state, self.log)
                return
            self.pipeline.enqueue_front(BuyShopEvent(player_id=pid, square_id=sq_id))

    def _handle_init_buy_vacant_plot(self, event: InitBuyVacantPlotEvent) -> None:
        pid, sq_id, cost = event.player_id, event.square_id, event.cost
        options = event.options
        if self.input.choose_buy_shop(self.state, pid, sq_id, cost, self.log):
            dev_type = self.input.choose_vacant_plot_type(self.state, pid, sq_id, options, self.log)
            if dev_type not in options:
                self.log.log(f"Invalid development type: {dev_type}")
                self.input.notify(self.state, self.log)
            else:
                self.pipeline.enqueue_front(
                    BuyVacantPlotEvent(player_id=pid, square_id=sq_id, development_type=dev_type)
                )

    def _handle_init_forced_buyout(self, event: InitForcedBuyoutEvent) -> None:
        pid, sq_id = event.player_id, event.square_id
        if self.input.choose_forced_buyout(self.state, pid, sq_id, event.buyout_cost, self.log):
            self.pipeline.enqueue_front(ForcedBuyoutEvent(buyer_id=pid, square_id=sq_id))

    def _handle_init_invest(self, event: InitInvestEvent) -> None:
        pid = event.player_id
        investable = event.investable_shops
        if not investable:
            return
        choice = self.input.choose_investment(self.state, pid, investable, self.log)
        if choice is None:
            return
        sq_id, amount = choice
        valid_ids = {s["square_id"] for s in investable}
        if sq_id not in valid_ids or amount <= 0:
            self.log.log("Invalid investment choice.")
            self.input.notify(self.state, self.log)
            return
        match = next(s for s in investable if s["square_id"] == sq_id)
        if amount > match["max_capital"]:
            self.log.log("Investment exceeds max capital.")
            self.input.notify(self.state, self.log)
            return
        player = self.state.get_player(pid)
        if not can_cover_with_cash_and_stock(self.state, player, amount):
            self.log.log("Not enough cash and stock to invest.")
            self.input.notify(self.state, self.log)
            return
        self.pipeline.enqueue_front(
            InvestInShopEvent(player_id=pid, square_id=sq_id, amount=amount)
        )

    def _handle_init_buy_stock(self, event: InitBuyStockEvent) -> None:
        pid = event.player_id
        stock_choice = self.input.choose_stock_buy(self.state, pid, self.log)
        if stock_choice is None:
            return
        district_id, qty = stock_choice
        if self._validate_stock_buy(pid, district_id, qty):
            self.pipeline.enqueue_front(
                BuyStockEvent(player_id=pid, district_id=district_id, quantity=qty)
            )

    def _handle_init_sell_stock(self, event: InitSellStockEvent) -> None:
        pid = event.player_id
        stock_choice = self.input.choose_stock_sell(self.state, pid, self.log)
        if stock_choice is None:
            return
        district_id, qty = stock_choice
        if self._validate_stock_sell(pid, district_id, qty):
            self.pipeline.enqueue_front(
                SellStockEvent(player_id=pid, district_id=district_id, quantity=qty)
            )

    def _handle_init_renovate(self, event: InitRenovateEvent) -> None:
        pid, sq_id = event.player_id, event.square_id
        options = event.options
        if not options:
            return
        choice = self.input.choose_renovation(self.state, pid, sq_id, options, self.log)
        if choice is None:
            return
        if choice not in options:
            self.log.log(f"Invalid renovation type: {choice}")
            self.input.notify(self.state, self.log)
            return
        self.pipeline.enqueue_front(
            RenovatePropertyEvent(player_id=pid, square_id=sq_id, new_type=choice)
        )

    def _handle_init_cannon(self, event: InitCannonEvent) -> None:
        pid = event.player_id
        targets = event.targets
        if not targets:
            return
        target_pid = self.input.choose_cannon_target(self.state, pid, targets, self.log)
        valid_pids = {t["player_id"] for t in targets}
        if target_pid not in valid_pids:
            self.log.log("Invalid cannon target.")
            self.input.notify(self.state, self.log)
            return
        target = self.state.get_player(target_pid)
        target_sq = self.state.board.squares[target.position]
        # Cannon normally skips destination pass/land actions. The bank is a
        # deliberate exception: its pass action handles conditional promotion
        # followed by the unconditional stock opportunity.
        if target_sq.type == SquareType.BANK:
            self.pipeline.enqueue_front(PassActionEvent(player_id=pid, square_id=target.position))

        # Suit-granting destinations retain their existing cannon exception.
        suit_to_collect: str | None = None
        if (
            target_sq.type in (SquareType.SUIT, SquareType.CHANGE_OF_SUIT)
            and target_sq.suit is not None
        ):
            suit_to_collect = target_sq.suit
        elif target_sq.type == SquareType.SUIT_YOURSELF:
            from road_to_riches.models.suit import Suit

            suit_to_collect = Suit.WILD.value
        if suit_to_collect is not None:
            self.pipeline.enqueue_front(CollectSuitEvent(player_id=pid, suit=suit_to_collect))
        self.pipeline.enqueue_front(WarpEvent(player_id=pid, target_square_id=target.position))

    def _handle_venture_card_event(self, event: VentureCardEvent) -> None:
        self._handle_venture_card(event.player_id)

    def _handle_roll_again(self, event: RollAgainEvent) -> None:
        pid = event.player_id
        self.log.log("Roll On! Rolling again...")
        self.input.notify(self.state, self.log)
        self._move_snapshots.clear()
        self._move_log_checkpoints.clear()
        self._path_taken.clear()
        # Remove pending EndTurnEvent/TurnEvent — the new roll cycle will produce new ones.
        saved_events = self.pipeline.drain_pending()
        self.pipeline.enqueue(RollEvent(player_id=pid))
        for evt in saved_events:
            if isinstance(evt, (EndTurnEvent, TurnEvent)):
                continue
            self.pipeline.enqueue(evt)

    def _handle_liquidation_phase(self, player_id: int) -> None:
        """Two-phase forced liquidation: sell, then auction the sold shops.

        Sell phase: while cash < 0 and the player still has sellable assets,
        prompt them to sell a shop (75% to player, shop becomes unowned, queued
        for auction) or a quantity of stock (immediate cash). Stops when the
        player is back in the green or has no assets left.

        Auction phase: for each shop sold in order, run a blind-bid auction
        among the other active players. Winner pays the bank (not the
        liquidating player, who already received 75%). Shops with no bids stay
        unowned.
        """
        if not needs_liquidation(self.state, player_id):
            return

        self.log.log(f"Player {player_id} has negative cash! Must sell assets.")
        self.input.notify(self.state, self.log)

        auction_queue: list[int] = []

        # --- Sell phase ---
        while needs_liquidation(self.state, player_id):
            options = get_liquidation_options(self.state, player_id)
            if not options["shops"] and not options["stock"]:
                break
            choice = self.input.choose_liquidation(self.state, player_id, options, self.log)
            try:
                asset_type, asset_id, quantity = choice
            except (TypeError, ValueError):
                self.log.log("Invalid liquidation choice.")
                self.input.notify(self.state, self.log)
                continue
            if asset_type == "shop":
                if asset_id not in [s["square_id"] for s in options["shops"]]:
                    self.log.log("Invalid liquidation choice.")
                    self.input.notify(self.state, self.log)
                    continue
                self._execute_event(SellShopToBankEvent(player_id=player_id, square_id=asset_id))
                auction_queue.append(asset_id)
            elif asset_type == "stock":
                held = self.state.get_player(player_id).owned_stock.get(asset_id, 0)
                if asset_id not in options["stock"] or held <= 0:
                    self.log.log("Invalid liquidation choice.")
                    self.input.notify(self.state, self.log)
                    continue
                price = self.state.stock.get_price(asset_id).current_price
                if price <= 0:
                    self.log.log("Cannot liquidate stock with nonpositive price.")
                    self.input.notify(self.state, self.log)
                    continue
                qty = quantity if quantity > 0 else held
                qty = min(qty, held)
                self._execute_event(
                    SellStockEvent(player_id=player_id, district_id=asset_id, quantity=qty)
                )
            else:
                self.log.log("Invalid liquidation type.")
                self.input.notify(self.state, self.log)
                continue

        # --- Auction phase ---
        for sq_id in auction_queue:
            self._run_liquidation_auction(seller_id=player_id, square_id=sq_id)

    def _run_liquidation_auction(self, seller_id: int, square_id: int) -> None:
        """Run a blind auction for a shop the bank is holding after liquidation."""
        base_value = self.state.board.squares[square_id].shop_base_value or 0
        self.log.log(
            f"Auctioning square {square_id} (base value: {base_value}G) — proceeds go to the bank."
        )
        self.input.notify(self.state, self.log)

        best_bidder: int | None = None
        best_bid = 0
        for p in self.state.active_players:
            if p.player_id == seller_id:
                continue
            bid = self.input.choose_auction_bid(
                self.state, p.player_id, square_id, best_bid + 1, self.log
            )
            if bid is not None and bid > best_bid and bid <= p.ready_cash:
                best_bid = bid
                best_bidder = p.player_id

        self._execute_event(
            LiquidationAuctionSellEvent(
                square_id=square_id,
                winner_id=best_bidder,
                winning_bid=best_bid,
            )
        )

    # ------------------------------------------------------------------
    # Venture card handling
    # ------------------------------------------------------------------

    def _handle_venture_card(self, player_id: int) -> None:
        """Draw a venture card and execute its script."""
        deck = self.state.venture_deck
        if deck is None:
            # Fallback to legacy single-script mode
            self.run_script(str(resolve_resource_path(self.config.venture_script)), player_id)
            return

        # Initialize grid if needed
        if self.state.venture_grid is None:
            from road_to_riches.models.venture_grid import VentureGrid

            self.state.venture_grid = VentureGrid()

        grid = self.state.venture_grid

        # Reset grid if full
        if grid.is_full():
            grid.reset()

        # Player picks an unclaimed cell
        row, col = self.input.choose_venture_cell(self.state, player_id, self.log)

        # Claim the cell and check for line bonuses
        claim_event = ClaimVentureCellEvent(player_id=player_id, row=row, col=col)
        self._execute_event(claim_event)
        bonus = claim_event.get_result()
        self.input.notify(self.state, self.log)
        if bonus > 0:
            self._execute_event(
                TransferCashEvent(from_player_id=None, to_player_id=player_id, amount=bonus)
            )
            self.log.log(f"Player {player_id} completed a line! Bonus: {bonus}G!")
            self.input.notify(self.state, self.log)

        # Draw and execute the card
        card = deck.draw()
        self.log.log(f"Venture Card: {card.name} — {card.description}")
        self.input.notify(self.state, self.log)
        self._execute_event(
            PresentationBarrierEvent(
                player_id=player_id,
                presentation_type="venture_card_revealed",
                data={
                    "player_id": player_id,
                    "card_id": card.card_id,
                    "name": card.name,
                    "description": card.description,
                },
            )
        )
        self.run_script(card.script_path, player_id)

    # ------------------------------------------------------------------
    # Script execution
    # ------------------------------------------------------------------

    def run_script(self, script_path: str, player_id: int) -> None:
        """Execute a venture card script (generator or plain function).

        Drives the generator to completion. Yielded objects are either:
        - GameEvent instances: enqueued into the pipeline, get_result() sent back
        - ScriptCommand instances: handled for I/O (messages, decisions, dice rolls)
        """
        import os

        if not os.path.exists(script_path):
            self.log.log(f"[yellow]Script not found: {script_path}, skipping.[/yellow]")
            return
        gen = load_script_generator(script_path, self.state, player_id)
        if gen is None:
            return

        result: Any = None
        try:
            cmd = gen.send(None)
            while True:
                if isinstance(cmd, ScriptCommand):
                    result = self._handle_script_io(cmd, player_id)
                elif isinstance(cmd, RollEvent):
                    # Extra roll from script — run full movement sub-loop
                    self._do_extra_roll(cmd.player_id)
                    result = None
                elif isinstance(cmd, RollForEventEvent):
                    # Roll for event — execute, log, return roll value
                    cmd.execute(self.state)
                    roll = cmd.get_result()
                    self.log.log(f"Player {cmd.player_id} rolls a {roll}!")
                    self.input.notify_dice(roll, 0, purpose="event", animate=True)
                    self.input.notify(self.state, self.log)
                    result = roll
                elif isinstance(cmd, GameEvent):
                    self._execute_event(cmd)
                    result = cmd.get_result()
                else:
                    raise ValueError(f"Script yielded unexpected type: {type(cmd).__name__}")
                cmd = gen.send(result)
        except StopIteration:
            pass

    def _handle_script_io(self, cmd: ScriptCommand, player_id: int) -> Any:
        """Handle a script I/O command (not a pipeline event)."""
        if isinstance(cmd, Message):
            self.log.log(cmd.text)
            self.input.notify(self.state, self.log)
            return None

        if isinstance(cmd, Decision):
            target_pid = cmd.player_id if cmd.player_id is not None else player_id
            return self.input.choose_script_decision(
                self.state,
                target_pid,
                cmd.prompt,
                cmd.options,
                self.log,
            )

        if isinstance(cmd, ChooseSquare):
            return self.input.choose_any_square(
                self.state,
                cmd.player_id,
                cmd.prompt,
                self.log,
            )

        raise ValueError(f"Unknown script command: {type(cmd).__name__}")

    def _do_extra_roll(self, player_id: int) -> None:
        """Perform a bonus roll+move+land cycle (no pre-roll menu).

        This is called during script execution (e.g. "Roll the dice again!")
        and needs to run a synchronous movement sub-loop before returning
        control to the script.
        """
        # Clear undo state for the bonus roll
        self._move_snapshots.clear()
        self._move_log_checkpoints.clear()
        self._path_taken.clear()

        # Run a synchronous sub-loop: enqueue roll events and dispatch them
        # until the stop action completes.
        sub_pipeline = EventPipeline()
        # We temporarily swap pipelines
        main_pipeline = self.pipeline
        self.pipeline = sub_pipeline

        self.pipeline.enqueue(RollEvent(player_id=player_id))

        # Dispatch through the bonus roll's land actions, but leave turn
        # advancement to the caller's already-pending EndTurnEvent.
        while not self.pipeline.is_empty:
            if isinstance(self.pipeline.peek(), EndTurnEvent):
                break
            event = self.pipeline.process_next(self.state)
            if event is None:
                break
            self._dispatch(event)
            msg = self._log_event(event)
            self._record_diagnostic_event(event, msg)

        main_pipeline.history.extend(sub_pipeline.history)

        # Restore main pipeline
        self.pipeline = main_pipeline

    # ------------------------------------------------------------------
    # Negotiation helpers (unchanged from old code)
    # ------------------------------------------------------------------

    def _handle_auction(self, event: InitAuctionEvent) -> None:
        """Player auctions one of their shops."""
        player_id = event.player_id
        choice = self.input.choose_shop_to_auction(self.state, player_id, self.log)
        if choice is None:
            return

        sq_id = choice
        player = self.state.get_player(player_id)
        if sq_id not in player.owned_properties:
            self.log.log("Invalid auction: you don't own that shop.")
            self.input.notify(self.state, self.log)
            return
        if sq_id < 0 or sq_id >= len(self.state.board.squares):
            self.log.log("Invalid square ID.")
            self.input.notify(self.state, self.log)
            return
        sq = self.state.board.squares[sq_id]
        base_value = sq.shop_base_value or 0
        self.log.log(
            f"Player {player_id} puts square {sq_id} up for auction! (base value: {base_value}G)"
        )
        self.input.notify(self.state, self.log)

        best_bidder: int | None = None
        best_bid = 0
        for p in self.state.active_players:
            if p.player_id == player_id:
                continue
            bid = self.input.choose_auction_bid(
                self.state, p.player_id, sq_id, best_bid + 1, self.log
            )
            if bid is not None and bid > best_bid and bid <= p.ready_cash:
                best_bid = bid
                best_bidder = p.player_id

        self.pipeline.enqueue_front(
            AuctionSellEvent(
                seller_id=player_id,
                square_id=sq_id,
                winner_id=best_bidder,
                winning_bid=best_bid,
            )
        )

    def _handle_buy_negotiation(self, event: InitBuyShopOfferEvent) -> None:
        """Player offers to buy another player's shop."""
        from road_to_riches.events.game_events import TransferPropertyEvent

        player_id = event.player_id
        result = self.input.choose_shop_to_buy(self.state, player_id, self.log)
        if result is None:
            return

        target_pid, sq_id, offer_price = result

        if (
            sq_id < 0
            or sq_id >= len(self.state.board.squares)
            or target_pid < 0
            or target_pid >= len(self.state.players)
        ):
            self.log.log("Invalid buy offer.")
            return
        sq = self.state.board.squares[sq_id]
        if (
            target_pid == player_id
            or sq.property_owner is None
            or sq.property_owner != target_pid
            or offer_price <= 0
        ):
            self.log.log("Invalid buy offer.")
            return

        self.log.log(
            f"Player {player_id} offers to buy square {sq_id} "
            f"from Player {target_pid} for {offer_price}G."
        )
        self.input.notify(self.state, self.log)

        offer = {
            "type": "buy",
            "buyer_id": player_id,
            "seller_id": target_pid,
            "square_id": sq_id,
            "price": offer_price,
        }
        response = self.input.choose_accept_offer(self.state, target_pid, offer, self.log)
        if response == "accept":
            self.pipeline.enqueue_front(
                TransferPropertyEvent(
                    from_player_id=target_pid,
                    to_player_id=player_id,
                    square_id=sq_id,
                    price=offer_price,
                )
            )
            self.log.log(f"Deal accepted! Square {sq_id} sold for {offer_price}G.")
        elif response == "counter":
            counter_price = self.input.choose_counter_price(
                self.state, target_pid, offer_price, self.log, offer=offer
            )
            self.log.log(f"Player {target_pid} counter-offers at {counter_price}G.")
            offer["price"] = counter_price
            final = self.input.choose_accept_offer(self.state, player_id, offer, self.log)
            if final == "accept":
                self.pipeline.enqueue_front(
                    TransferPropertyEvent(
                        from_player_id=target_pid,
                        to_player_id=player_id,
                        square_id=sq_id,
                        price=counter_price,
                    )
                )
                self.log.log(f"Counter accepted! Square {sq_id} sold for {counter_price}G.")
            else:
                self.log.log("Deal rejected.")
        else:
            self.log.log("Offer rejected.")

    def _handle_sell_negotiation(self, event: InitSellShopOfferEvent) -> None:
        """Player offers to sell one of their shops to another player."""
        from road_to_riches.events.game_events import TransferPropertyEvent

        player_id = event.player_id
        result = self.input.choose_shop_to_sell(self.state, player_id, self.log)
        if result is None:
            return

        target_pid, sq_id, asking_price = result

        if (
            sq_id < 0
            or sq_id >= len(self.state.board.squares)
            or target_pid < 0
            or target_pid >= len(self.state.players)
        ):
            self.log.log("Invalid sell offer.")
            return
        sq = self.state.board.squares[sq_id]
        if target_pid == player_id or sq.property_owner != player_id or asking_price <= 0:
            self.log.log("Invalid sell offer.")
            return

        self.log.log(
            f"Player {player_id} offers to sell square {sq_id} "
            f"to Player {target_pid} for {asking_price}G."
        )
        self.input.notify(self.state, self.log)

        offer = {
            "type": "sell",
            "seller_id": player_id,
            "buyer_id": target_pid,
            "square_id": sq_id,
            "price": asking_price,
        }
        response = self.input.choose_accept_offer(self.state, target_pid, offer, self.log)
        if response == "accept":
            self.pipeline.enqueue_front(
                TransferPropertyEvent(
                    from_player_id=player_id,
                    to_player_id=target_pid,
                    square_id=sq_id,
                    price=asking_price,
                )
            )
            self.log.log(f"Deal accepted! Square {sq_id} sold for {asking_price}G.")
        elif response == "counter":
            counter_price = self.input.choose_counter_price(
                self.state, target_pid, asking_price, self.log, offer=offer
            )
            self.log.log(f"Player {target_pid} counter-offers at {counter_price}G.")
            offer["price"] = counter_price
            final = self.input.choose_accept_offer(self.state, player_id, offer, self.log)
            if final == "accept":
                self.pipeline.enqueue_front(
                    TransferPropertyEvent(
                        from_player_id=player_id,
                        to_player_id=target_pid,
                        square_id=sq_id,
                        price=counter_price,
                    )
                )
                self.log.log(f"Counter accepted! Square {sq_id} sold for {counter_price}G.")
            else:
                self.log.log("Deal rejected.")
        else:
            self.log.log("Offer rejected.")

    def _handle_trade(self, event: InitTradeShopEvent) -> None:
        """Player proposes a multi-shop trade with another player."""
        player_id = event.player_id
        proposal = self.input.choose_trade(self.state, player_id, self.log)
        if proposal is None:
            return

        target_pid = proposal.get("target_player_id")
        offer_shops = proposal.get("offer_shops", [])
        request_shops = proposal.get("request_shops", [])
        gold_offer = proposal.get("gold_offer", 0)

        if (
            target_pid is None
            or target_pid == player_id
            or not isinstance(target_pid, int)
            or target_pid < 0
            or target_pid >= len(self.state.players)
        ):
            self.log.log("Invalid trade target.")
            self.input.notify(self.state, self.log)
            return
        player = self.state.get_player(player_id)
        target = self.state.get_player(target_pid)
        for sq_id in offer_shops:
            if sq_id not in player.owned_properties:
                self.log.log(f"You don't own shop {sq_id}.")
                self.input.notify(self.state, self.log)
                return
        for sq_id in request_shops:
            if sq_id not in target.owned_properties:
                self.log.log(f"Player {target_pid} doesn't own shop {sq_id}.")
                self.input.notify(self.state, self.log)
                return

        desc_parts = []
        if offer_shops:
            desc_parts.append(f"giving shops {offer_shops}")
        if request_shops:
            desc_parts.append(f"requesting shops {request_shops}")
        if gold_offer > 0:
            desc_parts.append(f"offering {gold_offer}G")
        elif gold_offer < 0:
            desc_parts.append(f"requesting {-gold_offer}G")
        self.log.log(
            f"Player {player_id} proposes trade with Player {target_pid}: " + ", ".join(desc_parts)
        )
        self.input.notify(self.state, self.log)

        offer = {
            "type": "trade",
            "proposer_id": player_id,
            "target_id": target_pid,
            "offer_shops": offer_shops,
            "request_shops": request_shops,
            "gold_offer": gold_offer,
        }
        response = self.input.choose_accept_offer(self.state, target_pid, offer, self.log)
        if response == "accept":
            self._execute_trade(player_id, target_pid, offer_shops, request_shops, gold_offer)
            self.log.log("Trade accepted!")
        elif response == "counter":
            counter_gold = self.input.choose_counter_price(
                self.state, target_pid, gold_offer, self.log, offer=offer
            )
            self.log.log(f"Player {target_pid} counter-offers with gold: {counter_gold}G.")
            offer["gold_offer"] = counter_gold
            final = self.input.choose_accept_offer(self.state, player_id, offer, self.log)
            if final == "accept":
                self._execute_trade(player_id, target_pid, offer_shops, request_shops, counter_gold)
                self.log.log("Counter-trade accepted!")
            else:
                self.log.log("Trade rejected.")
        else:
            self.log.log("Trade rejected.")

    def _execute_trade(
        self,
        proposer_id: int,
        target_id: int,
        offer_shops: list[int],
        request_shops: list[int],
        gold_offer: int,
    ) -> None:
        """Execute a trade by enqueuing transfer events for shops and gold."""
        from road_to_riches.events.game_events import TransferPropertyEvent

        events: list[GameEvent] = []
        for sq_id in offer_shops:
            events.append(
                TransferPropertyEvent(
                    from_player_id=proposer_id,
                    to_player_id=target_id,
                    square_id=sq_id,
                    price=0,
                )
            )
        for sq_id in request_shops:
            events.append(
                TransferPropertyEvent(
                    from_player_id=target_id,
                    to_player_id=proposer_id,
                    square_id=sq_id,
                    price=0,
                )
            )
        if gold_offer > 0:
            events.append(
                TransferCashEvent(
                    from_player_id=proposer_id,
                    to_player_id=target_id,
                    amount=gold_offer,
                )
            )
        elif gold_offer < 0:
            events.append(
                TransferCashEvent(
                    from_player_id=target_id,
                    to_player_id=proposer_id,
                    amount=-gold_offer,
                )
            )
        # enqueue_front in reverse to preserve order
        for evt in reversed(events):
            self.pipeline.enqueue_front(evt)

    # ------------------------------------------------------------------
    # Validation helpers
    # ------------------------------------------------------------------

    def _validate_stock_buy(self, player_id: int, district_id: int, qty: int) -> bool:
        """Validate a stock buy request. Returns True if valid."""
        if qty <= 0:
            self.log.log("Invalid stock quantity.")
            self.input.notify(self.state, self.log)
            return False
        if district_id < 0 or district_id >= len(self.state.stock.stocks):
            self.log.log("Invalid district.")
            self.input.notify(self.state, self.log)
            return False
        price = self.state.stock.get_price(district_id).current_price
        total_cost = price * qty
        player = self.state.get_player(player_id)
        if player.ready_cash < total_cost:
            self.log.log(f"Not enough cash to buy {qty} stock (costs {total_cost}G).")
            self.input.notify(self.state, self.log)
            return False
        if qty > 99:
            self.log.log("Cannot buy more than 99 stock in one opportunity.")
            self.input.notify(self.state, self.log)
            return False
        return True

    def _validate_stock_sell(self, player_id: int, district_id: int, qty: int) -> bool:
        """Validate a stock sell request. Returns True if valid."""
        if qty <= 0:
            self.log.log("Invalid stock quantity.")
            self.input.notify(self.state, self.log)
            return False
        if district_id < 0 or district_id >= len(self.state.stock.stocks):
            self.log.log("Invalid district.")
            self.input.notify(self.state, self.log)
            return False
        player = self.state.get_player(player_id)
        held = player.owned_stock.get(district_id, 0)
        if qty > held:
            self.log.log(f"You only hold {held} stock in district {district_id}.")
            self.input.notify(self.state, self.log)
            return False
        return True
