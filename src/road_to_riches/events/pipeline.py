from __future__ import annotations

import logging
from collections import defaultdict, deque
from collections.abc import Callable
from dataclasses import dataclass

from road_to_riches.engine.bankruptcy import LiquidationAuctionSellEvent
from road_to_riches.engine.property import current_rent, max_capital
from road_to_riches.events.event import GameEvent
from road_to_riches.events.game_events import (
    AuctionSellEvent,
    BuyShopEvent,
    ForcedBuyoutEvent,
    TransferPropertyEvent,
)
from road_to_riches.models.game_state import GameState
from road_to_riches.models.square_type import SquareType

logger = logging.getLogger(__name__)


def _shop_acquisition(event: GameEvent) -> tuple[int | None, int] | None:
    match event:
        case BuyShopEvent(player_id=buyer, square_id=square_id):
            return buyer, square_id
        case ForcedBuyoutEvent(buyer_id=buyer, square_id=square_id):
            return buyer, square_id
        case TransferPropertyEvent(to_player_id=buyer, square_id=square_id):
            return buyer, square_id
        case (
            AuctionSellEvent(winner_id=buyer, square_id=square_id)
            | LiquidationAuctionSellEvent(winner_id=buyer, square_id=square_id)
        ):
            return buyer, square_id
        case _:
            return None


def _stock_prices(state: GameState) -> dict[int, int]:
    return {price.district_id: price.current_price for price in state.stock.stocks}


def _capture_district(
    state: GameState, buyer: int, district_id: int, incoming: list[int], cause: str
) -> Callable[[], dict | None]:
    board = state.board
    district = [
        square for square in board.squares
        if square.property_district == district_id and square.type == SquareType.SHOP
    ]
    owned = [square for square in district if square.property_owner == buyer]
    previous = {
        square.id: (current_rent(board, square), max_capital(board, square))
        for square in owned
    }
    for square_id in incoming:
        square = board.squares[square_id]
        # The incoming shop joins the buyer's chain from its standalone rates.
        previous[square_id] = (
            current_rent(board, square, owned_count=1),
            max_capital(board, square, owned_count=1),
        )

    def expansion() -> dict | None:
        acquired = [
            board.squares[square_id] for square_id in incoming
            if board.squares[square_id].property_owner == buyer
        ]
        retained = [square for square in owned if square.property_owner == buyer]
        final_count = len(retained) + len(acquired)
        if not acquired or final_count <= max(1, len(owned)):
            return None
        shops = []
        for square in district:
            if square.property_owner != buyer:
                continue
            old_rent, old_max_capital = previous[square.id]
            shops.append({
                "square_id": square.id,
                "old_owned_count": 1 if square.id in incoming else len(owned),
                "old_rent": old_rent,
                "new_rent": current_rent(board, square),
                "old_max_capital": old_max_capital,
                "new_max_capital": max_capital(board, square),
            })
        return {
            "player_id": buyer,
            "district_id": district_id,
            "acquired_square_id": acquired[-1].id,
            "previous_owned_count": len(owned),
            "owned_count": final_count,
            "total_shops": len(district),
            "shops": shops,
            "cause_event": cause,
        }

    return expansion


def _capture_shop_expansions(
    state: GameState, events: list[GameEvent], cause: str
) -> list[Callable[[], dict | None]]:
    incoming: dict[tuple[int, int], list[int]] = defaultdict(list)
    for event in events:
        if not (acquisition := _shop_acquisition(event)):
            continue
        buyer, square_id = acquisition
        square = state.board.squares[square_id]
        if (
            buyer is not None
            and square.type == SquareType.SHOP
            and square.property_district is not None
            and square.property_owner != buyer
        ):
            incoming[buyer, square.property_district].append(square_id)
    return [
        _capture_district(state, buyer, district_id, list(dict.fromkeys(square_ids)), cause)
        for (buyer, district_id), square_ids in incoming.items()
    ]


@dataclass
class _TradePresentation:
    events: list[GameEvent]
    expansions: list[Callable[[], dict | None]]
    stock_prices_before: dict[int, int]


@dataclass
class EventLog:
    event: GameEvent
    player_id: int | None = None


class EventPipeline:
    """Processes game events sequentially, supporting chained events."""

    def __init__(self) -> None:
        self._queue: deque[GameEvent] = deque()
        self.history: list[EventLog] = []
        self._trade_presentations: dict[int, _TradePresentation] = {}

    def _log_queue(self, action: str) -> None:
        if logger.isEnabledFor(logging.DEBUG):
            names = [e.event_type for e in self._queue]
            logger.debug("%s | queue: [%s]", action, ", ".join(names) if names else "empty")

    def enqueue(self, event: GameEvent) -> None:
        """Add an event to the end of the queue."""
        self._queue.append(event)
        self._log_queue(f"enqueue {event.event_type}")

    def enqueue_front(self, event: GameEvent) -> None:
        """Add an event to the front of the queue (for immediate follow-ups)."""
        self._queue.appendleft(event)
        self._log_queue(f"enqueue_front {event.event_type}")

    def enqueue_trade(self, state: GameState, events: list[GameEvent]) -> None:
        """Queue normal settlement events and stage their combined presentation."""
        trade = _TradePresentation(
            events,
            _capture_shop_expansions(state, events, "TradeShop"),
            _stock_prices(state),
        )
        for event in reversed(events):
            self._trade_presentations[id(event)] = trade
            self.enqueue_front(event)

    def process_next(self, state: GameState) -> GameEvent | None:
        """Process the next event in the queue. Returns the event or None if empty.

        If execute() returns follow-up events, they are enqueued at the front
        of the queue (in order) so they process before any previously queued events.
        """
        if not self._queue:
            return None
        event = self._queue.popleft()
        logger.debug("processing %s", event.event_type)
        trade = self._trade_presentations.pop(id(event), None)
        if trade is None:
            prices_before = _stock_prices(state)
            expansions = _capture_shop_expansions(state, [event], event.event_type)
        elif event is trade.events[-1]:
            prices_before = trade.stock_prices_before
            expansions = trade.expansions
        else:
            # The other side and any gold settle before the trade is presented.
            prices_before = {}
            expansions = []
        follow_ups = event.execute(state)
        event._district_shop_expansions = [
            data for expansion in expansions if (data := expansion()) is not None
        ]
        event._stock_price_changes = [
            (price.district_id, prices_before[price.district_id], price.current_price)
            for price in state.stock.stocks
            if prices_before.get(price.district_id, price.current_price) != price.current_price
        ]
        self.history.append(EventLog(event=event, player_id=state.current_player.player_id))
        if follow_ups:
            for fu in reversed(follow_ups):
                self.enqueue_front(fu)
        self._log_queue(f"after {event.event_type}")
        return event

    def peek(self) -> GameEvent | None:
        """Return the next event without removing it, or None if empty."""
        return self._queue[0] if self._queue else None

    def clear(self) -> None:
        """Remove all pending events from the queue."""
        self._queue.clear()

    def drain_pending(self) -> list[GameEvent]:
        """Remove and return all pending events in queue order."""
        events = list(self._queue)
        self._queue.clear()
        self._log_queue("drain_pending")
        return events

    @property
    def pending(self) -> int:
        return len(self._queue)

    @property
    def is_empty(self) -> bool:
        return len(self._queue) == 0
