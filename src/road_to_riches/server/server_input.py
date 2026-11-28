"""Server-side PlayerInput that routes requests to specific players over WebSocket.

Each input request is sent only to the client controlling that player_id.
Broadcast messages (log, dice, state_sync, game_over) go to all clients.
"""

from __future__ import annotations

import asyncio
import copy
import logging
import threading
from collections import deque
from typing import Any
from uuid import uuid4

from road_to_riches.engine.affordability import stock_liquidation_value
from road_to_riches.engine.game_loop import GameLog, PlayerInput
from road_to_riches.models.game_state import GameState
from road_to_riches.models.serialize import game_state_to_dict
from road_to_riches.protocol import (
    SLOW_CLIENT_CLOSE_CODE,
    SLOW_CLIENT_CLOSE_REASON,
    InputRequest,
    InputRequestType,
    PresentationRequest,
    encode,
    msg_dice,
    msg_game_over,
    msg_input_request,
    msg_log,
    msg_log_retract,
    msg_presentation_request,
    msg_presentation_resolved,
    msg_state_sync,
    msg_ui_notification,
)
from road_to_riches.server.presentation_pacer import PresentationPacer, state_beat

logger = logging.getLogger(__name__)

DEFAULT_MAX_OUTBOUND_MESSAGES = 128


class WebSocketPlayerInput(PlayerInput):
    """PlayerInput that routes requests to specific player clients.

    The game loop runs in a thread. This class uses an asyncio event loop
    (from the server) to send messages, and a threading.Event to block
    until the correct client responds.
    """

    def __init__(
        self,
        loop: asyncio.AbstractEventLoop,
        game_id: str | None = None,
        *,
        max_outbound_messages: int = DEFAULT_MAX_OUTBOUND_MESSAGES,
    ) -> None:
        if max_outbound_messages < 1:
            raise ValueError("max_outbound_messages must be at least 1")
        self._loop = loop
        self._game_id = game_id
        self._max_outbound_messages = max_outbound_messages
        self._player_ws: dict[int, Any] = {}  # player_id -> WebSocket
        self._ws_players: dict[int, list[int]] = {}  # ws id -> list of player_ids
        self._all_ws: list[Any] = []  # all connected WebSockets (for broadcast)
        self._send_queues: dict[Any, asyncio.Queue[str]] = {}
        self._send_tasks: dict[Any, asyncio.Task] = {}
        self._send_backlog: dict[Any, int] = {}
        self._send_lock = threading.Lock()
        self._overflowed_ws: set[Any] = set()
        self._slow_close_tasks: set[asyncio.Task[None]] = set()
        self._response: Any = None
        self._response_ready = threading.Event()
        self._expecting_player: int | None = None  # which player_id we're waiting for
        self._expecting_request_type: InputRequestType | None = None
        self._pending_request: InputRequest | None = None
        self._pending_presentation: PresentationRequest | None = None
        self._presentation_ack_ready = threading.Event()
        self._last_dice: tuple[int, int] | None = None
        self._recent_log: deque[str] = deque(maxlen=100)
        self.pacer = PresentationPacer(self._broadcast, self._player_ws, game_id)
        self._paced_logs: list[str] = []
        self._introduced_player: int | None = None

    def set_client_for_player(self, player_id: int, ws: Any) -> None:
        """Register a WebSocket as the client for a specific player.

        A single client can control multiple players (local multiplayer).
        """
        self._player_ws[player_id] = ws
        ws_id = id(ws)
        if ws_id not in self._ws_players:
            self._ws_players[ws_id] = []
        self._ws_players[ws_id].append(player_id)
        if ws not in self._all_ws:
            self._all_ws.append(ws)

    def remove_client_for_player(self, player_id: int) -> None:
        """Unregister a player's client."""
        ws = self._player_ws.pop(player_id, None)
        if ws is not None:
            ws_id = id(ws)
            if ws_id in self._ws_players:
                pids = self._ws_players[ws_id]
                if player_id in pids:
                    pids.remove(player_id)
                if not pids:
                    self.pacer.remove(ws)
                    del self._ws_players[ws_id]
                    if ws in self._all_ws:
                        self._all_ws.remove(ws)
                    self._stop_sender(ws)

    def receive_response(self, value: Any, ws: Any, player_id: int | None = None) -> bool:
        """Called by the server when a client sends an input_response.

        Accept only explicit responses from the WebSocket assigned to the
        player currently being prompted.
        """
        if self._expecting_player is None:
            logger.warning("Ignoring input response when no player is expected")
            return False
        if player_id is None:
            logger.warning(
                "Ignoring response without player_id (expecting player %d)",
                self._expecting_player,
            )
            return False
        if player_id != self._expecting_player:
            logger.warning(
                "Ignoring response from player %d (expecting player %d)",
                player_id,
                self._expecting_player,
            )
            return False
        expected_ws = self._player_ws.get(self._expecting_player)
        if expected_ws is not ws:
            logger.warning(
                "Ignoring response for player %d from unassigned WebSocket",
                self._expecting_player,
            )
            return False
        if self._expecting_request_type is InputRequestType.CHOOSE_VENTURE_CELL:
            if self._response_ready.is_set():
                return False
            request = self._pending_request
            cells = request.data["cells"] if request else []
            if not isinstance(value, (tuple, list)) or len(value) != 2:
                return False
            row, col = value
            if (
                type(row) is not int
                or type(col) is not int
                or not 0 <= row < len(cells)
                or not 0 <= col < len(cells[row])
                or cells[row][col] is not None
            ):
                return False
        self._response = value
        self._response_ready.set()
        return True

    async def send_message_to_client(self, ws: Any, msg: dict) -> None:
        """Send one message without overlapping a registered client's sender."""
        raw = encode(msg)
        if ws not in self._all_ws:
            await ws.send(raw)
            return
        self._send_raw(ws, raw)
        await self.wait_for_client_messages(ws)

    def receive_presentation_ack(
        self,
        request_id: str | None,
        ws: Any,
        player_id: int | None = None,
    ) -> None:
        """Accept an acknowledgment only from the presentation's owning player."""
        request = self._pending_presentation
        if request is None:
            logger.warning("Ignoring presentation acknowledgment when none is pending")
            return
        if request_id != request.request_id:
            logger.warning(
                "Ignoring stale presentation acknowledgment %r (expecting %s)",
                request_id,
                request.request_id,
            )
            return
        if player_id != request.player_id:
            logger.warning(
                "Ignoring presentation acknowledgment from player %r (owner is %d)",
                player_id,
                request.player_id,
            )
            return
        if self._player_ws.get(request.player_id) is not ws:
            logger.warning(
                "Ignoring presentation acknowledgment for player %d from unassigned WebSocket",
                request.player_id,
            )
            return
        if self._presentation_ack_ready.is_set():
            logger.debug("Ignoring duplicate acknowledgment for presentation %s", request_id)
            return
        self._presentation_ack_ready.set()

    def can_save_game(self, ws: Any, player_id: int | None) -> bool:
        """Return whether this connection may save at the active prompt."""
        if player_id is None:
            return False
        if self._expecting_request_type is not InputRequestType.PRE_ROLL:
            return False
        if player_id != self._expecting_player:
            return False
        return self._player_ws.get(player_id) is ws

    def _broadcast(self, msg: dict) -> None:
        """Send a message to all connected clients (from game thread)."""
        raw = encode(msg)
        for ws in list(self._all_ws):
            self._send_raw(ws, raw)

    def _send_to_player(self, player_id: int, msg: dict) -> None:
        """Send a message to a specific player's client."""
        ws = self._player_ws.get(player_id)
        if ws is None:
            logger.error("No client for player %d", player_id)
            return
        raw = encode(msg)
        self._send_raw(ws, raw)

    def _send_raw(self, ws: Any, raw: str) -> None:
        """Queue one websocket message on that connection's ordered sender."""
        self._ensure_sender(ws)
        if not self._loop.is_running():
            return

        with self._send_lock:
            if ws in self._overflowed_ws or ws not in self._send_backlog:
                return
            if self._send_backlog[ws] >= self._max_outbound_messages:
                self._overflowed_ws.add(ws)
                overflowed = True
            else:
                self._send_backlog[ws] += 1
                overflowed = False

        if overflowed:
            self._schedule_outbound_overflow(ws)
            return

        try:
            running_loop = asyncio.get_running_loop()
        except RuntimeError:
            running_loop = None

        if running_loop is self._loop:
            self._enqueue_reserved(ws, raw)
            return

        self._loop.call_soon_threadsafe(self._enqueue_reserved, ws, raw)

    def _ensure_sender(self, ws: Any) -> None:
        """Start the per-websocket sender task if it does not exist yet."""
        with self._send_lock:
            if ws not in self._send_queues:
                self._send_queues[ws] = asyncio.Queue(
                    maxsize=self._max_outbound_messages,
                )
                self._send_backlog[ws] = 0

        if ws in self._send_tasks or not self._loop.is_running():
            return

        def start() -> None:
            if ws in self._send_tasks:
                return
            queue = self._send_queues.get(ws)
            if queue is not None:
                self._send_tasks[ws] = self._loop.create_task(self._send_loop(ws, queue))

        try:
            running_loop = asyncio.get_running_loop()
        except RuntimeError:
            running_loop = None

        if running_loop is self._loop:
            start()
        else:
            self._loop.call_soon_threadsafe(start)

    def _enqueue_reserved(self, ws: Any, raw: str) -> None:
        """Move a previously reserved message into its asyncio send queue."""
        queue = self._send_queues.get(ws)
        with self._send_lock:
            overflowed = ws in self._overflowed_ws
        if queue is None or overflowed:
            self._release_outbound_slot(ws)
            return

        try:
            queue.put_nowait(raw)
        except asyncio.QueueFull:
            self._release_outbound_slot(ws)
            with self._send_lock:
                first_overflow = ws not in self._overflowed_ws
                self._overflowed_ws.add(ws)
            if first_overflow:
                self._schedule_outbound_overflow(ws)

    def _release_outbound_slot(self, ws: Any) -> None:
        with self._send_lock:
            backlog = self._send_backlog.get(ws)
            if backlog is not None and backlog > 0:
                self._send_backlog[ws] = backlog - 1

    def _schedule_outbound_overflow(self, ws: Any) -> None:
        def handle() -> None:
            queue = self._send_queues.get(ws)
            if queue is not None:
                while True:
                    try:
                        queue.get_nowait()
                    except asyncio.QueueEmpty:
                        break
                    else:
                        queue.task_done()
                        self._release_outbound_slot(ws)

            logger.warning(
                "Closing slow websocket after %d buffered outbound messages",
                self._max_outbound_messages,
            )
            task = self._loop.create_task(self._close_slow_client(ws))
            self._slow_close_tasks.add(task)
            task.add_done_callback(self._slow_close_tasks.discard)

        try:
            running_loop = asyncio.get_running_loop()
        except RuntimeError:
            running_loop = None

        if running_loop is self._loop:
            handle()
        else:
            self._loop.call_soon_threadsafe(handle)

    async def _close_slow_client(self, ws: Any) -> None:
        try:
            await ws.close(
                code=SLOW_CLIENT_CLOSE_CODE,
                reason=SLOW_CLIENT_CLOSE_REASON,
            )
        except Exception:
            logger.exception("Failed to close slow websocket client")

    async def _send_loop(self, ws: Any, queue: asyncio.Queue[str]) -> None:
        """Send queued messages sequentially so one client observes engine order."""
        while True:
            raw = await queue.get()
            try:
                await ws.send(raw)
            except Exception:
                logger.exception("Failed to send websocket message")
                return
            finally:
                queue.task_done()
                self._release_outbound_slot(ws)

    async def wait_for_client_messages(self, ws: Any) -> None:
        """Wait until all messages already queued for one client are sent."""
        queue = self._send_queues.get(ws)
        if queue is not None:
            await queue.join()

    def _stop_sender(self, ws: Any) -> None:
        """Stop and forget the sender task for a disconnected websocket."""
        queue = self._send_queues.pop(ws, None)
        task = self._send_tasks.pop(ws, None)
        with self._send_lock:
            self._send_backlog.pop(ws, None)
            self._overflowed_ws.discard(ws)

        def stop() -> None:
            if queue is not None:
                while True:
                    try:
                        queue.get_nowait()
                    except asyncio.QueueEmpty:
                        break
                    else:
                        queue.task_done()
            if task is not None and not task.done():
                task.cancel()

        if self._loop.is_running():
            self._loop.call_soon_threadsafe(stop)

    def _send_state(self, state: GameState) -> None:
        """Send full game state to all clients."""
        self._publish_state(copy.deepcopy(game_state_to_dict(state)))

    def _publish_state(
        self, after: dict, *, district_expansion: dict | None = None
    ) -> None:
        beat = state_beat(self.pacer.published, after) if self.pacer.published else None
        if self.pacer.enabled and beat:
            kind, data = beat
            if kind == "piece_moved":
                data["remaining"] = self._last_dice[1] if self._last_dice else None
            if kind == "turn_started":
                self._introduced_player = data["player_id"]
            if kind == "state_changed" and district_expansion:
                data["district_shop_expansion"] = district_expansion
            self.pacer.run(after, kind, data, data["player_id"])
        self.pacer.published = after
        self._broadcast(msg_state_sync(after, game_id=self._game_id))
        self._release_paced_logs()

    def send_snapshot_to_client(self, ws: Any, state: GameState) -> None:
        """Send current state, dice, and any active prompt to one client."""
        beat = self.pacer.snapshot()
        self._send_raw(
            ws,
            encode(
                {
                    **msg_state_sync(
                        beat["before"] if beat else game_state_to_dict(state), game_id=self._game_id
                    ),
                    "reset_presentation": True,
                }
            ),
        )
        if self._last_dice is not None:
            value, remaining = self._last_dice
            self._send_raw(
                ws,
                encode(
                    msg_dice(
                        value,
                        remaining,
                        game_id=self._game_id,
                        purpose="movement",
                        animate=False,
                    )
                ),
            )
        if beat:
            self._send_raw(ws, encode({**beat, "snapshot": True}))
            if self._pending_presentation is not None:
                legacy = msg_presentation_request(self._pending_presentation, game_id=self._game_id)
                legacy.update(coordinated=True, snapshot=True)
                self._send_raw(ws, encode(legacy))
            return
        if self._pending_request is not None:
            request = msg_input_request(self._pending_request, game_id=self._game_id)
            self._send_raw(ws, encode({**request, "snapshot": True}))
        if self._pending_presentation is not None:
            presentation = msg_presentation_request(
                self._pending_presentation, game_id=self._game_id
            )
            self._send_raw(ws, encode({**presentation, "snapshot": True}))

    def _request_input(self, req: InputRequest, state: GameState) -> Any:
        """Broadcast input request to all clients, accept response only from target player."""
        self._send_state(state)
        if self.pacer.enabled:
            req = InputRequest(req.type, req.player_id, {**req.data, "_presentation_paced": True})
        if (
            self.pacer.enabled
            and req.type is InputRequestType.PRE_ROLL
            and self._introduced_player != req.player_id
        ):
            self._introduced_player = req.player_id
            self.pacer.run(game_state_to_dict(state), "turn_started", {}, req.player_id)
        self._response_ready.clear()
        self._response = None
        self._expecting_player = req.player_id
        self._expecting_request_type = req.type
        self._pending_request = req
        # Broadcast so all clients can update their display
        self._broadcast(msg_input_request(req, game_id=self._game_id))
        logger.debug("Waiting for response to %s (player %d)", req.type, req.player_id)
        self._response_ready.wait()
        self._expecting_player = None
        self._expecting_request_type = None
        self._pending_request = None
        logger.debug("Got response: %r", self._response)
        return self._response

    def _flush_log(self, log: GameLog) -> None:
        for msg in log.messages:
            if self.pacer.enabled:
                self._paced_logs.append(msg)
            else:
                self._recent_log.append(msg)
                self._broadcast(msg_log(msg, game_id=self._game_id))
        log.clear()

    def _release_paced_logs(self) -> None:
        for message in self._paced_logs:
            self._recent_log.append(message)
            self._broadcast(msg_log(message, game_id=self._game_id))
        self._paced_logs.clear()

    def report_context(self) -> dict[str, Any]:
        """Return current presentation/input context for optional bug evidence."""
        pending_prompt = None
        if self._pending_request is not None:
            pending_prompt = {
                "type": self._pending_request.type.value,
                "player_id": self._pending_request.player_id,
                "data": self._pending_request.data,
            }
        pending_presentation = None
        if self._pending_presentation is not None:
            pending_presentation = {
                "request_id": self._pending_presentation.request_id,
                "type": self._pending_presentation.presentation_type,
                "player_id": self._pending_presentation.player_id,
                "data": self._pending_presentation.data,
            }
        movement_dice = None
        if self._last_dice is not None:
            movement_dice = {
                "value": self._last_dice[0],
                "remaining": self._last_dice[1],
            }
        return {
            "pending_prompt": pending_prompt,
            "pending_presentation": pending_presentation,
            "movement_dice": movement_dice,
            "recent_log": list(self._recent_log),
        }

    # --- PlayerInput interface ---

    def choose_pre_roll_action(self, state: GameState, player_id: int, log: GameLog) -> str:
        self._flush_log(log)
        player = state.get_player(player_id)
        return self._request_input(
            InputRequest(
                type=InputRequestType.PRE_ROLL,
                player_id=player_id,
                data={
                    "cash": player.ready_cash,
                    "level": player.level,
                    "has_stock": bool(player.owned_stock),
                    "has_shops": bool(player.owned_properties),
                },
            ),
            state,
        )

    def choose_path(
        self,
        state: GameState,
        player_id: int,
        choices: list[int],
        remaining: int,
        can_undo: bool,
        log: GameLog,
    ) -> int | str:
        self._flush_log(log)
        player = state.get_player(player_id)
        current_sq = state.board.squares[player.position]
        descs = []
        for sq_id in choices:
            sq = state.board.squares[sq_id]
            descs.append(
                {
                    "square_id": sq_id,
                    "type": sq.type.value,
                    "position": list(sq.position),
                }
            )
        from_pos = None
        if can_undo and player.from_square is not None:
            from_sq = state.board.squares[player.from_square]
            from_pos = list(from_sq.position)
        return self._request_input(
            InputRequest(
                type=InputRequestType.CHOOSE_PATH,
                player_id=player_id,
                data={
                    "choices": descs,
                    "remaining": remaining,
                    "can_undo": can_undo,
                    "current_position": list(current_sq.position),
                    "undo_position": from_pos,
                },
            ),
            state,
        )

    def confirm_stop(
        self,
        state: GameState,
        player_id: int,
        square_id: int,
        can_undo: bool,
        log: GameLog,
    ) -> bool:
        self._flush_log(log)
        player = state.get_player(player_id)
        sq = state.board.squares[square_id]
        undo_pos = None
        if can_undo and player.from_square is not None:
            from_sq = state.board.squares[player.from_square]
            undo_pos = list(from_sq.position)
        return self._request_input(
            InputRequest(
                type=InputRequestType.CONFIRM_STOP,
                player_id=player_id,
                data={
                    "square_id": square_id,
                    "square_type": sq.type.value,
                    "can_undo": can_undo,
                    "current_position": list(sq.position),
                    "undo_position": undo_pos,
                },
            ),
            state,
        )

    def choose_buy_shop(
        self, state: GameState, player_id: int, square_id: int, cost: int, log: GameLog
    ) -> bool:
        self._flush_log(log)
        player = state.get_player(player_id)
        sq = state.board.squares[square_id]
        return self._request_input(
            InputRequest(
                type=InputRequestType.BUY_SHOP,
                player_id=player_id,
                data={
                    "square_id": square_id,
                    "district": sq.property_district,
                    "cost": cost,
                    "cash": player.ready_cash,
                },
            ),
            state,
        )

    def choose_investment(
        self, state: GameState, player_id: int, investable: list[dict], log: GameLog
    ) -> tuple[int, int] | None:
        self._flush_log(log)
        player = state.get_player(player_id)
        data = {
            "investable": investable,
            "cash": player.ready_cash,
            "spendable_cash": player.ready_cash + stock_liquidation_value(state, player),
        }
        if investable and "bonus_share_step" in investable[0]:
            data["bonus_share_step"] = investable[0]["bonus_share_step"]
            data["bonus_request_id"] = uuid4().hex
        return self._request_input(
            InputRequest(type=InputRequestType.INVEST, player_id=player_id, data=data),
            state,
        )

    def choose_stock_buy(
        self, state: GameState, player_id: int, log: GameLog
    ) -> tuple[int, int] | None:
        self._flush_log(log)
        player = state.get_player(player_id)
        stocks = [
            {"district_id": sp.district_id, "price": sp.current_price} for sp in state.stock.stocks
        ]
        return self._request_input(
            InputRequest(
                type=InputRequestType.BUY_STOCK,
                player_id=player_id,
                data={"stocks": stocks, "cash": player.ready_cash},
            ),
            state,
        )

    def choose_stock_sell(
        self, state: GameState, player_id: int, log: GameLog
    ) -> tuple[int, int] | None:
        self._flush_log(log)
        player = state.get_player(player_id)
        holdings = {}
        for d_id, qty in player.owned_stock.items():
            price = state.stock.get_price(d_id).current_price
            holdings[d_id] = {"quantity": qty, "price": price}
        return self._request_input(
            InputRequest(
                type=InputRequestType.SELL_STOCK,
                player_id=player_id,
                data={"holdings": holdings, "cash": player.ready_cash},
            ),
            state,
        )

    def choose_cannon_target(
        self, state: GameState, player_id: int, targets: list[dict], log: GameLog
    ) -> int:
        self._flush_log(log)
        return self._request_input(
            InputRequest(
                type=InputRequestType.CANNON_TARGET,
                player_id=player_id,
                data={"targets": targets},
            ),
            state,
        )

    def choose_vacant_plot_type(
        self, state: GameState, player_id: int, square_id: int, options: list[str], log: GameLog
    ) -> str:
        self._flush_log(log)
        return self._request_input(
            InputRequest(
                type=InputRequestType.VACANT_PLOT_TYPE,
                player_id=player_id,
                data={"square_id": square_id, "options": options},
            ),
            state,
        )

    def choose_forced_buyout(
        self, state: GameState, player_id: int, square_id: int, cost: int, log: GameLog
    ) -> bool:
        self._flush_log(log)
        return self._request_input(
            InputRequest(
                type=InputRequestType.FORCED_BUYOUT,
                player_id=player_id,
                data={"square_id": square_id, "cost": cost},
            ),
            state,
        )

    def choose_auction_bid(
        self, state: GameState, player_id: int, square_id: int, min_bid: int, log: GameLog,
        *, auction: dict | None = None,
    ) -> int | None:
        self._flush_log(log)
        return self._request_input(
            InputRequest(
                type=InputRequestType.AUCTION_BID,
                player_id=player_id,
                data={
                    "square_id": square_id,
                    "min_bid": min_bid,
                    **(auction or {}),
                    "cash": state.get_player(player_id).ready_cash,
                },
            ),
            state,
        )

    def choose_shop_to_auction(self, state: GameState, player_id: int, log: GameLog) -> int | None:
        self._flush_log(log)
        player = state.get_player(player_id)
        shops = [
            {"square_id": sq_id, "value": state.board.squares[sq_id].shop_current_value}
            for sq_id in player.owned_properties
        ]
        return self._request_input(
            InputRequest(
                type=InputRequestType.CHOOSE_SHOP_AUCTION,
                player_id=player_id,
                data={"shops": shops},
            ),
            state,
        )

    def choose_shop_to_buy(
        self, state: GameState, player_id: int, log: GameLog
    ) -> tuple[int, int, int] | None:
        self._flush_log(log)
        return self._request_input(
            InputRequest(
                type=InputRequestType.CHOOSE_SHOP_BUY,
                player_id=player_id,
                data={"cash": state.get_player(player_id).ready_cash},
            ),
            state,
        )

    def choose_shop_to_sell(
        self, state: GameState, player_id: int, log: GameLog
    ) -> tuple[int, int, int] | None:
        self._flush_log(log)
        player = state.get_player(player_id)
        shops = [
            {"square_id": sq_id, "value": state.board.squares[sq_id].shop_current_value}
            for sq_id in player.owned_properties
        ]
        return self._request_input(
            InputRequest(
                type=InputRequestType.CHOOSE_SHOP_SELL,
                player_id=player_id,
                data={"shops": shops},
            ),
            state,
        )

    def choose_accept_offer(
        self, state: GameState, player_id: int, offer: dict, log: GameLog
    ) -> str:
        self._flush_log(log)
        return self._request_input(
            InputRequest(
                type=InputRequestType.ACCEPT_OFFER,
                player_id=player_id,
                data={"offer": offer},
            ),
            state,
        )

    def choose_counter_price(
        self,
        state: GameState,
        player_id: int,
        original_price: int,
        log: GameLog,
        offer: dict | None = None,
    ) -> int | None:
        self._flush_log(log)
        data: dict = {"original_price": original_price}
        if offer is not None:
            data["offer"] = offer
        return self._request_input(
            InputRequest(
                type=InputRequestType.COUNTER_PRICE,
                player_id=player_id,
                data=data,
            ),
            state,
        )

    def choose_renovation(
        self, state: GameState, player_id: int, square_id: int, options: list[str], log: GameLog
    ) -> str | None:
        self._flush_log(log)
        return self._request_input(
            InputRequest(
                type=InputRequestType.RENOVATE,
                player_id=player_id,
                data={"square_id": square_id, "options": options},
            ),
            state,
        )

    def choose_trade(self, state: GameState, player_id: int, log: GameLog) -> dict | None:
        self._flush_log(log)
        player = state.get_player(player_id)
        shops = [
            {"square_id": sq_id, "value": state.board.squares[sq_id].shop_current_value}
            for sq_id in player.owned_properties
        ]
        return self._request_input(
            InputRequest(
                type=InputRequestType.TRADE,
                player_id=player_id,
                data={"shops": shops, "cash": player.ready_cash},
            ),
            state,
        )

    def choose_liquidation(
        self, state: GameState, player_id: int, options: dict, log: GameLog
    ) -> tuple[str, int, int]:
        self._flush_log(log)
        return self._request_input(
            InputRequest(
                type=InputRequestType.LIQUIDATION,
                player_id=player_id,
                data={"options": options, "cash": state.get_player(player_id).ready_cash},
            ),
            state,
        )

    def choose_script_decision(
        self,
        state: GameState,
        player_id: int,
        prompt: str,
        options: dict[str, Any],
        log: GameLog,
    ) -> Any:
        self._flush_log(log)
        return self._request_input(
            InputRequest(
                type=InputRequestType.SCRIPT_DECISION,
                player_id=player_id,
                data={"prompt": prompt, "options": options},
            ),
            state,
        )

    def choose_any_square(
        self,
        state: GameState,
        player_id: int,
        prompt: str,
        log: GameLog,
    ) -> int:
        self._flush_log(log)
        squares = [
            {"square_id": sq.id, "type": sq.type.value, "position": list(sq.position)}
            for sq in state.board.squares
        ]
        return self._request_input(
            InputRequest(
                type=InputRequestType.CHOOSE_ANY_SQUARE,
                player_id=player_id,
                data={"prompt": prompt, "squares": squares},
            ),
            state,
        )

    def choose_venture_cell(
        self,
        state: GameState,
        player_id: int,
        log: GameLog,
    ) -> tuple[int, int]:
        self._flush_log(log)
        grid = state.venture_grid
        cells = [row.copy() for row in grid.cells] if grid else []
        return self._request_input(
            InputRequest(
                type=InputRequestType.CHOOSE_VENTURE_CELL,
                player_id=player_id,
                data={"cells": cells},
            ),
            state,
        )

    def notify(self, state: GameState, log: GameLog) -> None:
        self._flush_log(log)
        self._send_state(state)

    def notify_dice(
        self,
        value: int,
        remaining: int,
        *,
        purpose: str = "movement",
        animate: bool = False,
    ) -> None:
        if purpose == "movement":
            self._last_dice = (value, remaining)
        self._broadcast(
            msg_dice(
                value,
                remaining,
                game_id=self._game_id,
                purpose=purpose,
                animate=animate,
            )
        )

    def _settlement_before_stock_reveal(self, state: GameState) -> dict:
        snapshot = copy.deepcopy(game_state_to_dict(state))
        if self.pacer.published is not None:
            snapshot["stock"]["stocks"] = self.pacer.published["stock"]["stocks"]
        return snapshot

    def show_auction_result(self, state: GameState, data: dict) -> None:
        if self.pacer.enabled:
            receipt = dict(data)
            expansion = receipt.pop("district_shop_expansion", None)
            beat_data = {"auction_result": receipt}
            if expansion:
                beat_data["district_shop_expansion"] = expansion
            self.pacer.run(
                self._settlement_before_stock_reveal(state),
                "state_changed",
                beat_data,
                state.current_player.player_id,
            )

    def show_district_shop_expansion(self, state: GameState, data: dict) -> None:
        if not self.pacer.enabled:
            return
        settlement = self._settlement_before_stock_reveal(state)
        # An auction already published its receipt through show_auction_result.
        self._publish_state(settlement, district_expansion=data)
        stages = []
        if data["cause_event"] == "BuyShopEvent":
            stages.append(("intro", -1))
        if data["owned_count"] == data["total_shops"]:
            stages.extend((("monopoly", -1), ("overview", -1)))
        stages.extend(("shop", i) for i in range(len(data["shops"])))
        stages.append(("return", -1))
        for stage, shop_index in stages:
            stage_data = {**data, "stage": stage, "shop_index": shop_index}
            if stage in {"overview", "return"}:
                self.pacer.run(
                    settlement, "district_shop_expanded", stage_data, data["player_id"]
                )
                continue
            self.present(
                state,
                PresentationRequest(
                    request_id=uuid4().hex,
                    presentation_type="district_shop_expanded",
                    player_id=data["player_id"],
                    data=stage_data,
                ),
            )

    def notify_ui(self, notification_type: str, data: dict[str, Any] | None = None) -> None:
        if notification_type == "suit_collected":
            return  # Suit counts already arrive with the authoritative state update.
        self._broadcast(msg_ui_notification(notification_type, data, game_id=self._game_id))

    def present(self, state: GameState, request: PresentationRequest) -> None:
        """Broadcast a presentation and block until its owning socket acknowledges."""
        self._presentation_ack_ready.clear()
        self._pending_presentation = request
        if self.pacer.enabled:
            legacy = msg_presentation_request(request, game_id=self._game_id)
            legacy["coordinated"] = True
            self._broadcast(legacy)
            if request.presentation_type == "district_shop_expanded":
                after = self._settlement_before_stock_reveal(state)
            else:
                after = copy.deepcopy(game_state_to_dict(state))
            if request.presentation_type == "stock_price_changed" and self.pacer.published:
                # An engine event can change several districts at once. Reveal
                # only this district; later barriers carry their own endpoints.
                previous = {s["district_id"]: s for s in self.pacer.published["stock"]["stocks"]}
                district = request.data.get("district_id")
                after["stock"]["stocks"] = [
                    s if s["district_id"] == district else previous.get(s["district_id"], s)
                    for s in after["stock"]["stocks"]
                ]
            self.pacer.run(
                after,
                request.presentation_type,
                request.data,
                request.player_id,
                request_id=request.request_id,
                confirmation=self._presentation_ack_ready,
            )
            self._pending_presentation = None
            self._broadcast(msg_state_sync(self.pacer.published, game_id=self._game_id))
            self._release_paced_logs()
            return
        self._send_state(state)
        self._broadcast(msg_presentation_request(request, game_id=self._game_id))
        logger.debug(
            "Waiting for presentation %s acknowledgment from player %d",
            request.request_id,
            request.player_id,
        )
        self._presentation_ack_ready.wait()
        self._broadcast(msg_presentation_resolved(request.request_id, game_id=self._game_id))
        self._pending_presentation = None
        logger.debug("Presentation %s acknowledged", request.request_id)

    def retract_log(self, count: int) -> None:
        self._broadcast(msg_log_retract(count, game_id=self._game_id))

    def send_game_over(self, winner: int | None, state: GameState | None = None) -> None:
        self._broadcast(
            msg_game_over(
                winner,
                game_id=self._game_id,
                state=game_state_to_dict(state) if state is not None else None,
            )
        )
