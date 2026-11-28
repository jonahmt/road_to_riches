"""Concrete game events for property, stock, promotion, and square interactions."""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import uuid4

from road_to_riches.engine.affordability import stock_liquidation_value
from road_to_riches.engine.property import current_rent, max_capital
from road_to_riches.engine.statuses import (
    CLOSED,
    COMMISSION,
    get_player_commission,
    get_rent_modifier,
    is_shop_closed,
)
from road_to_riches.events.event import GameEvent
from road_to_riches.events.registry import register_event
from road_to_riches.models.game_state import GameState
from road_to_riches.models.player_state import PlayerState
from road_to_riches.models.suit import Suit

# =============================================================================
# Property Events
# =============================================================================


@register_event
@dataclass
class PresentationBarrierEvent(GameEvent):
    """Pause gameplay for a semantic presentation owned by one player."""

    player_id: int
    presentation_type: str
    data: dict = field(default_factory=dict)
    request_id: str = field(default_factory=lambda: uuid4().hex)

    def execute(self, state: GameState) -> None:
        pass


@register_event
@dataclass
class BuyShopEvent(GameEvent):
    """Player buys an unowned shop."""

    player_id: int
    square_id: int

    def execute(self, state: GameState) -> None:
        player = state.get_player(self.player_id)
        square = state.board.squares[self.square_id]
        assert square.shop_base_value is not None
        assert square.property_owner is None

        cost = square.shop_base_value
        player.ready_cash -= cost
        square.property_owner = self.player_id
        player.owned_properties.append(self.square_id)

        # Update stock value component for the district
        if square.property_district is not None:
            _update_district_stock_value(state, square.property_district)

    def log_message(self) -> str | None:
        return f"Player {self.player_id} bought shop at square {self.square_id}!"


@register_event
@dataclass
class PayRentEvent(GameEvent):
    """Player lands on another player's shop and pays rent."""

    payer_id: int
    owner_id: int
    square_id: int
    _rent_amount: int = 0
    _dividends: list[tuple[int, int]] = field(default_factory=list, init=False)
    _commissions: list[tuple[int, int, int]] = field(default_factory=list, init=False)
    _district_id: int | None = None
    _rent_cash: dict[int, int] = field(default_factory=dict, init=False)

    def rent_due(self, state: GameState) -> int:
        square = state.board.squares[self.square_id]
        if is_shop_closed(square.statuses):
            return 0
        return int(current_rent(state.board, square) * get_rent_modifier(square.statuses))

    def execute(self, state: GameState) -> None:
        self._dividends = []
        self._commissions = []
        payer = state.get_player(self.payer_id)
        owner = state.get_player(self.owner_id)
        square = state.board.squares[self.square_id]
        self._district_id = square.property_district

        rent = self.rent_due(state)
        self._rent_amount = rent
        if not rent:
            return

        payer.ready_cash -= rent
        owner.ready_cash += rent

        # Commission: all players with commission status get a cut
        for p in state.active_players:
            if p.player_id == self.payer_id or p.player_id == self.owner_id:
                continue
            commission_pct = get_player_commission(p)
            if commission_pct > 0:
                commission = int(rent * commission_pct / 100.0)
                p.ready_cash += commission
                self._commissions.append((p.player_id, commission, commission_pct))

        # Capture the actual intermediate endpoint for staged browser presentation.
        self._rent_cash = {p.player_id: p.ready_cash for p in state.players}
        # Dividends: 20% of rent split among stockholders by weight (paid by bank)
        if square.property_district is not None:
            self._dividends = _pay_dividends(state, square.property_district, rent)

    def get_result(self) -> int:
        return self._rent_amount

    def presentation_data(self) -> dict:
        """Return protocol-neutral facts for the rent payment overlay."""
        return {
            "payer_id": self.payer_id,
            "owner_id": self.owner_id,
            "square_id": self.square_id,
            "district_id": self._district_id,
            "rent_amount": self._rent_amount,
            "rent_cash": self._rent_cash,
            "dividends": [
                {"player_id": player_id, "amount": amount}
                for player_id, amount in (self._dividends or [])
            ],
            "commissions": [
                {"player_id": player_id, "amount": amount, "percent": percent}
                for player_id, amount, percent in (self._commissions or [])
            ],
        }

    def log_message(self) -> str | None:
        if self._rent_amount <= 0:
            return None
        lines = [
            f"Player {self.payer_id} pays {self._rent_amount}G rent to Player {self.owner_id}."
        ]
        if self._dividends:
            for pid, amount in self._dividends:
                lines.append(f"  Dividend: Player {pid} receives {amount}G.")
        if self._commissions:
            for pid, amount, pct in self._commissions:
                lines.append(f"  Commission: Player {pid} receives {amount}G ({pct:g}%).")
        return "\n".join(lines)


@register_event
@dataclass
class InvestInShopEvent(GameEvent):
    """Player invests in one of their own shops."""

    player_id: int
    square_id: int
    amount: int
    bonus_share_step: int | None = field(default=None, kw_only=True)
    _invested: int = field(default=0, repr=False)
    _district_id: int = field(default=-1, repr=False)
    _price_before: int = field(default=0, repr=False)
    _price_after: int = field(default=0, repr=False)
    bonus_shares: int = field(default=0, init=False, repr=False)

    def execute(self, state: GameState) -> None:
        player = state.get_player(self.player_id)
        square = state.board.squares[self.square_id]
        assert square.property_owner == self.player_id
        assert square.shop_current_value is not None
        assert square.shop_base_value is not None
        assert square.property_district is not None

        spendable_cash = player.ready_cash + stock_liquidation_value(state, player)
        invest = min(self.amount, max_capital(state.board, square), spendable_cash)

        self.bonus_shares = 0
        if invest <= 0:
            return

        player.ready_cash -= invest
        square.shop_current_value += invest

        # Stock value component updates immediately on investment.
        # Capture before/after for logging.
        d_id = square.property_district
        self._district_id = d_id
        self._invested = invest
        self._price_before = state.stock.get_price(d_id).current_price
        _update_district_stock_value(state, d_id)
        self._price_after = state.stock.get_price(d_id).current_price

        if self.bonus_share_step:
            self.bonus_shares = invest // self.bonus_share_step
            if self.bonus_shares:
                _credit_stock(player, d_id, self.bonus_shares)

    def to_dict(self) -> dict:
        data = super().to_dict()
        data.pop("bonus_shares")
        if self.bonus_share_step is None:
            data.pop("bonus_share_step")
        return data

    def log_message(self) -> str | None:
        amount = self._invested if self._invested > 0 else self.amount
        msg = f"Player {self.player_id} invested {amount}G in square {self.square_id}!"
        if self._price_after != self._price_before and self._district_id >= 0:
            msg += (
                f" District {self._district_id} stock: {self._price_before} -> {self._price_after}"
            )
        if self.bonus_shares:
            shares = "share" if self.bonus_shares == 1 else "shares"
            msg += f" Earned {self.bonus_shares} bonus {shares} in District {self._district_id}."
        return msg

    def stock_bonus(self) -> tuple[int, int, int] | None:
        """Return the district, final price, and quantity of a completed bonus."""
        if self.bonus_shares:
            return self._district_id, self._price_after, self.bonus_shares
        return None


# =============================================================================
# Stock Events
# =============================================================================


def _credit_stock(player: PlayerState, district_id: int, quantity: int) -> None:
    holdings = player.owned_stock
    holdings[district_id] = holdings.get(district_id, 0) + quantity


@register_event
@dataclass
class BuyStockEvent(GameEvent):
    """Player buys stock in a district."""

    player_id: int
    district_id: int
    quantity: int

    def execute(self, state: GameState) -> None:
        player = state.get_player(self.player_id)
        price = state.stock.get_price(self.district_id)
        total_cost = self.quantity * price.current_price

        assert player.ready_cash >= total_cost

        player.ready_cash -= total_cost
        _credit_stock(player, self.district_id, self.quantity)

        # Buying >= 10 stock raises fluctuation at end of turn
        if self.quantity >= 10:
            delta = price.current_price // 16 + 1
            price.pending_fluctuation += delta

    def log_message(self) -> str | None:
        return (
            f"Player {self.player_id} bought {self.quantity} stock in district {self.district_id}."
        )


@register_event
@dataclass
class SellStockEvent(GameEvent):
    """Player sells stock in a district."""

    player_id: int
    district_id: int
    quantity: int

    def execute(self, state: GameState) -> None:
        player = state.get_player(self.player_id)
        price = state.stock.get_price(self.district_id)
        held = player.owned_stock.get(self.district_id, 0)
        sell_qty = min(self.quantity, held)

        total_value = sell_qty * price.current_price
        player.ready_cash += total_value
        player.owned_stock[self.district_id] = held - sell_qty
        if player.owned_stock[self.district_id] == 0:
            del player.owned_stock[self.district_id]

        # Selling >= 10 stock lowers fluctuation at end of turn
        if sell_qty >= 10:
            delta = price.current_price // 16 + 1
            price.pending_fluctuation -= delta

    def log_message(self) -> str | None:
        return f"Player {self.player_id} sold {self.quantity} stock in district {self.district_id}."


# =============================================================================
# Promotion Events
# =============================================================================


@register_event
@dataclass
class CollectSuitEvent(GameEvent):
    """Player collects a suit when passing a suit square."""

    player_id: int
    suit: str  # serialized as string for event system
    _collected: bool = False

    def execute(self, state: GameState) -> None:
        player = state.get_player(self.player_id)
        suit_enum = Suit(self.suit)
        if suit_enum == Suit.WILD:
            player.suits[suit_enum] = player.suits.get(suit_enum, 0) + 1
            self._collected = True
        elif player.suits.get(suit_enum, 0) == 0:
            player.suits[suit_enum] = 1
            self._collected = True

    def get_result(self) -> bool:
        return self._collected


@register_event
@dataclass
class PromotionEvent(GameEvent):
    """Player gets promoted at the bank."""

    player_id: int
    _bonus: int = 0
    _level: int = 0
    _previous_level: int = 0
    _base_bonus: int = 0
    _level_bonus: int = 0
    _shop_bonus: int = 0
    _comeback_bonus: int = 0
    _ready_cash_after: int = 0

    def execute(self, state: GameState) -> None:
        player = state.get_player(self.player_id)
        promo = state.board.promotion_info
        self._previous_level = player.level
        next_level = player.level + 1

        # Base salary
        self._base_bonus = promo.base_salary
        # Level bonus
        self._level_bonus = promo.salary_increment * (next_level - 1)
        # Shop value bonus
        total_shop_value = sum(
            state.board.squares[sq_id].shop_current_value or 0 for sq_id in player.owned_properties
        )
        self._shop_bonus = int(promo.shop_value_multiplier * total_shop_value)
        bonus = self._base_bonus + self._level_bonus + self._shop_bonus

        # Apply the base bonuses first
        player.ready_cash += bonus

        # Comeback bonus (level 4+)
        if next_level >= 4:
            player_nw = state.net_worth(player)
            best_nw = max(state.net_worth(p) for p in state.active_players)
            if player_nw < best_nw:
                self._comeback_bonus = int(promo.comeback_multiplier * (best_nw - player_nw))
                bonus += self._comeback_bonus
                player.ready_cash += self._comeback_bonus

        self._bonus = bonus
        player.level = next_level
        self._level = next_level
        self._ready_cash_after = player.ready_cash

        # Consume exactly 4 suits: prioritize real suits, then wilds
        standard = [Suit.SPADE, Suit.HEART, Suit.DIAMOND, Suit.CLUB]
        wilds_used = 0
        for s in standard:
            if player.suits.get(s, 0) > 0:
                del player.suits[s]
            else:
                wilds_used += 1
        wild_count = player.suits.get(Suit.WILD, 0)
        remaining_wilds = wild_count - wilds_used
        if remaining_wilds > 0:
            player.suits[Suit.WILD] = remaining_wilds
        elif Suit.WILD in player.suits:
            del player.suits[Suit.WILD]

    def get_result(self) -> int:
        return self._bonus

    def presentation_data(self) -> dict[str, int]:
        """Return protocol-neutral facts for a client promotion ceremony."""
        return {
            "player_id": self.player_id,
            "previous_level": self._previous_level,
            "next_level": self._level,
            "base_bonus": self._base_bonus,
            "level_bonus": self._level_bonus,
            "shop_bonus": self._shop_bonus,
            "comeback_bonus": self._comeback_bonus,
            "total_bonus": self._bonus,
            "ready_cash_after": self._ready_cash_after,
        }

    def log_message(self) -> str | None:
        suits = "♠♥♦♣"
        # _bonus and player.level are set during execute()
        return (
            f"{suits} Player {self.player_id} promoted to "
            f"level {self._level}! Receives {self._bonus}G! {suits}"
        )


# =============================================================================
# Square Landing Events
# =============================================================================


@register_event
@dataclass
class CloseShopsEvent(GameEvent):
    """Take a Break: close all of a player's shops for 1 turn cycle."""

    player_id: int

    def execute(self, state: GameState) -> None:
        from road_to_riches.engine.statuses import add_square_status

        player = state.get_player(self.player_id)
        num_players = len(state.active_players)
        for sq_id in player.owned_properties:
            add_square_status(state.board, sq_id, CLOSED, 0, num_players)


@register_event
@dataclass
class GainCommissionEvent(GameEvent):
    """Boon/Boom: player gains a commission status."""

    player_id: int
    percent: int  # 20 for boon, 50 for boom
    _duration: int = 0

    def execute(self, state: GameState) -> None:
        from road_to_riches.engine.statuses import add_player_status

        player = state.get_player(self.player_id)
        num_players = len(state.active_players)
        self._duration = num_players
        add_player_status(player, COMMISSION, self.percent, num_players)

    def log_message(self) -> str | None:
        return (
            f"Player {self.player_id} gains {self.percent}% commission for {self._duration} turns."
        )


@register_event
@dataclass
class TransferCashEvent(GameEvent):
    """Generic cash transfer between players or from/to bank.

    from_player_id=None means the bank pays.
    to_player_id=None means cash goes to the bank (removed from economy).
    """

    from_player_id: int | None
    to_player_id: int | None
    amount: int

    def execute(self, state: GameState) -> None:
        if self.from_player_id is not None:
            state.get_player(self.from_player_id).ready_cash -= self.amount
        if self.to_player_id is not None:
            state.get_player(self.to_player_id).ready_cash += self.amount


# =============================================================================
# Vacant Plot Events
# =============================================================================


@register_event
@dataclass
class BuyVacantPlotEvent(GameEvent):
    """Player buys a vacant plot and develops it into a property type."""

    player_id: int
    square_id: int
    development_type: str  # "VP_CHECKPOINT" or "VP_TAX_OFFICE"

    def execute(self, state: GameState) -> None:
        from road_to_riches.models.square_type import SquareType

        player = state.get_player(self.player_id)
        square = state.board.squares[self.square_id]
        assert square.shop_base_value is not None
        assert square.property_owner is None

        cost = square.shop_base_value
        player.ready_cash -= cost
        square.property_owner = self.player_id
        player.owned_properties.append(self.square_id)
        square.type = SquareType(self.development_type)

        if square.type == SquareType.VP_CHECKPOINT:
            square.checkpoint_toll = 10

        if square.property_district is not None:
            _update_district_stock_value(state, square.property_district)

    def log_message(self) -> str | None:
        return (
            f"Player {self.player_id} developed vacant plot "
            f"{self.square_id} as {self.development_type}!"
        )


@register_event
@dataclass
class PayCheckpointTollEvent(GameEvent):
    """Player pays toll at a checkpoint and toll increases."""

    payer_id: int
    owner_id: int
    square_id: int
    _toll_amount: int = 0

    def execute(self, state: GameState) -> None:
        square = state.board.squares[self.square_id]
        from road_to_riches.engine.statuses import is_shop_closed

        if is_shop_closed(square.statuses):
            # Closed: no toll paid, but the toll still ratchets up so it
            # is higher when the checkpoint reopens.
            self._toll_amount = 0
            square.checkpoint_toll += 10
            return

        self._toll_amount = square.checkpoint_toll
        payer = state.get_player(self.payer_id)
        owner = state.get_player(self.owner_id)
        payer.ready_cash -= self._toll_amount
        owner.ready_cash += self._toll_amount
        square.checkpoint_toll += 10

    def get_result(self) -> int:
        return self._toll_amount

    def log_message(self) -> str | None:
        if self._toll_amount <= 0:
            return None
        return (
            f"Player {self.payer_id} paid {self._toll_amount}G toll to "
            f"Player {self.owner_id} at checkpoint."
        )


@register_event
@dataclass
class RaiseCheckpointTollEvent(GameEvent):
    """Owner passes/lands on own checkpoint — raise toll by 10."""

    square_id: int

    def execute(self, state: GameState) -> None:
        state.board.squares[self.square_id].checkpoint_toll += 10


@register_event
@dataclass
class PayTaxEvent(GameEvent):
    """Tax office: player pays 4% of net worth to owner."""

    payer_id: int
    owner_id: int
    square_id: int
    _tax_amount: int = 0

    def execute(self, state: GameState) -> None:
        from road_to_riches.engine.statuses import is_shop_closed

        square = state.board.squares[self.square_id]
        if is_shop_closed(square.statuses):
            self._tax_amount = 0
            return
        payer = state.get_player(self.payer_id)
        owner = state.get_player(self.owner_id)
        nw = state.net_worth(payer)
        self._tax_amount = max(0, int(nw * 0.04))
        payer.ready_cash -= self._tax_amount
        owner.ready_cash += self._tax_amount

    def get_result(self) -> int:
        return self._tax_amount

    def log_message(self) -> str | None:
        if self._tax_amount <= 0:
            return None
        return f"Player {self.payer_id} pays {self._tax_amount}G tax to Player {self.owner_id}."


@register_event
@dataclass
class TaxOfficeOwnerBonusEvent(GameEvent):
    """Tax office owner lands on own tax office — receive 4% of own net worth."""

    player_id: int
    _bonus: int = 0

    def execute(self, state: GameState) -> None:
        player = state.get_player(self.player_id)
        nw = state.net_worth(player)
        self._bonus = max(0, int(nw * 0.04))
        player.ready_cash += self._bonus

    def get_result(self) -> int:
        return self._bonus


@register_event
@dataclass
class RenovatePropertyEvent(GameEvent):
    """Owner renovates a vacant plot property into a different type.

    Receives 75% of current value back, pays 100% of new type's base price.
    """

    player_id: int
    square_id: int
    new_type: str  # "VP_CHECKPOINT" or "VP_TAX_OFFICE"

    def execute(self, state: GameState) -> None:
        from road_to_riches.models.square_type import SquareType

        player = state.get_player(self.player_id)
        square = state.board.squares[self.square_id]
        assert square.property_owner == self.player_id
        assert square.shop_current_value is not None
        assert square.shop_base_value is not None

        refund = int(square.shop_current_value * 0.75)
        cost = square.shop_base_value
        player.ready_cash += refund - cost

        square.type = SquareType(self.new_type)
        square.shop_current_value = square.shop_base_value
        square.checkpoint_toll = 0
        if square.type == SquareType.VP_CHECKPOINT:
            square.checkpoint_toll = 10

        if square.property_district is not None:
            _update_district_stock_value(state, square.property_district)

    def log_message(self) -> str | None:
        return f"Player {self.player_id} renovated square {self.square_id} to {self.new_type}!"


# =============================================================================
# Shop Exchange Events
# =============================================================================


@register_event
@dataclass
class ForcedBuyoutEvent(GameEvent):
    """Player forcibly buys another player's shop for 5x value.

    Owner receives 3x value, 2x goes to bank.
    """

    buyer_id: int
    square_id: int
    _cost: int = 0

    def execute(self, state: GameState) -> None:
        buyer = state.get_player(self.buyer_id)
        square = state.board.squares[self.square_id]
        assert square.property_owner is not None
        assert square.property_owner != self.buyer_id
        assert square.shop_current_value is not None

        owner = state.get_player(square.property_owner)
        value = square.shop_current_value
        self._cost = value * 5

        buyer.ready_cash -= self._cost
        owner.ready_cash += value * 3
        # 2x goes to bank (removed from economy)

        # Transfer ownership
        owner.owned_properties.remove(self.square_id)
        square.property_owner = self.buyer_id
        buyer.owned_properties.append(self.square_id)

        if square.property_district is not None:
            _update_district_stock_value(state, square.property_district)

    def get_result(self) -> int:
        return self._cost

    def log_message(self) -> str | None:
        return f"Player {self.buyer_id} forced buyout of square {self.square_id}!"


@register_event
@dataclass
class TransferPropertyEvent(GameEvent):
    """Transfer a shop from one player to another at a given price.

    Used for buy/sell negotiation and trade settlements.
    """

    from_player_id: int
    to_player_id: int
    square_id: int
    price: int

    def execute(self, state: GameState) -> None:
        seller = state.get_player(self.from_player_id)
        buyer = state.get_player(self.to_player_id)
        square = state.board.squares[self.square_id]
        assert square.property_owner == self.from_player_id

        buyer.ready_cash -= self.price
        seller.ready_cash += self.price

        seller.owned_properties.remove(self.square_id)
        square.property_owner = self.to_player_id
        buyer.owned_properties.append(self.square_id)

        if square.property_district is not None:
            _update_district_stock_value(state, square.property_district)


@register_event
@dataclass
class AuctionSellEvent(GameEvent):
    """Auction result: shop sold to highest bidder or returned to bank.

    If winner_id is None, no bids — seller gets base value, shop becomes unowned.
    """

    seller_id: int
    square_id: int
    winner_id: int | None = None
    winning_bid: int = 0

    def execute(self, state: GameState) -> None:
        seller = state.get_player(self.seller_id)
        square = state.board.squares[self.square_id]
        assert square.property_owner == self.seller_id

        seller.owned_properties.remove(self.square_id)

        if self.winner_id is not None:
            winner = state.get_player(self.winner_id)
            winner.ready_cash -= self.winning_bid
            seller.ready_cash += self.winning_bid
            square.property_owner = self.winner_id
            winner.owned_properties.append(self.square_id)
        else:
            # No bids: seller gets base value, shop becomes unowned
            assert square.shop_base_value is not None
            seller.ready_cash += square.shop_base_value
            square.property_owner = None

        if square.property_district is not None:
            _update_district_stock_value(state, square.property_district)

    def log_message(self) -> str | None:
        if self.winner_id is not None:
            return (
                f"Player {self.winner_id} wins auction for square "
                f"{self.square_id} at {self.winning_bid}G!"
            )
        return f"No bids for square {self.square_id}. Player {self.seller_id} receives base value."


# =============================================================================
# Script Events
# =============================================================================


@register_event
@dataclass
class ScriptEvent(GameEvent):
    """Execute an external Python script to modify game state.

    The script must define a run(state, player_id) function.
    For simple scripts, run() can be a plain function (executed immediately).
    For complex scripts, run() should be a generator that yields ScriptCommand
    objects — these are driven by GameLoop.run_script() instead.

    NOTE: ScriptEvent.execute() only supports plain (non-generator) scripts.
    Generator scripts must be run via GameLoop.run_script().
    """

    player_id: int
    script_path: str
    _message: str = ""

    def execute(self, state: GameState) -> None:
        import importlib.util
        import inspect

        spec = importlib.util.spec_from_file_location("script", self.script_path)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        result = module.run(state, self.player_id)
        if inspect.isgenerator(result):
            raise RuntimeError(
                f"Script {self.script_path} uses generator pattern — "
                "it must be run via GameLoop.run_script(), not ScriptEvent.execute()."
            )
        if isinstance(result, str):
            self._message = result

    def get_result(self) -> str:
        return self._message


# =============================================================================
# Movement Events
# =============================================================================


@register_event
@dataclass
class WarpEvent(GameEvent):
    """Warp a player to a target square.

    If voluntary=True, the destination square's pass and land effects fire
    after the warp (used by venture cards like "Warp Anywhere").  Involuntary
    warps (doorway, backstreet) skip both pass and land effects.
    """

    player_id: int
    target_square_id: int
    voluntary: bool = False

    def execute(self, state: GameState) -> list[GameEvent] | None:
        player = state.get_player(self.player_id)
        player.from_square = None  # no prior square at warp destination
        player.position = self.target_square_id
        if self.voluntary:
            from road_to_riches.events.turn_events import (
                PassActionEvent,
                StopActionEvent,
            )

            return [
                PassActionEvent(player_id=self.player_id, square_id=self.target_square_id),
                StopActionEvent(player_id=self.player_id, square_id=self.target_square_id),
            ]
        return None

    def log_message(self) -> str | None:
        return f"Player {self.player_id} warped to square {self.target_square_id}!"


@register_event
@dataclass
class ClearDirectionLockEvent(GameEvent):
    """Clear a player's direction lock (from_square) when landing on a bank."""

    player_id: int

    def execute(self, state: GameState) -> None:
        player = state.get_player(self.player_id)
        player.from_square = None


@register_event
@dataclass
class ClaimVentureCellEvent(GameEvent):
    """Claim a cell on the venture grid for a player.

    execute() claims the cell and computes any line bonuses.
    get_result() returns the total bonus earned.
    """

    player_id: int
    row: int
    col: int
    _bonus: int = 0

    def execute(self, state: GameState) -> None:
        self._bonus = state.venture_grid.claim(self.row, self.col, self.player_id)

    def get_result(self) -> int:
        return self._bonus


@register_event
@dataclass
class RotateSuitEvent(GameEvent):
    """Rotate the suit on a Change of Suit square to the next suit."""

    square_id: int

    def execute(self, state: GameState) -> None:
        square = state.board.squares[self.square_id]
        if square.suit is not None:
            next_suit = Suit(square.suit).next()
            if next_suit is not None:
                square.suit = next_suit


# =============================================================================
# Debug Events
# =============================================================================


@register_event
@dataclass
class DebugRemoveSuitEvent(GameEvent):
    """Remove a suit from a player."""

    player_id: int
    suit: str

    def execute(self, state: GameState) -> None:
        player = state.get_player(self.player_id)
        suit_enum = Suit(self.suit)
        if suit_enum in player.suits:
            if player.suits[suit_enum] <= 1:
                del player.suits[suit_enum]
            else:
                player.suits[suit_enum] -= 1


@register_event
@dataclass
class DebugSetShopValueEvent(GameEvent):
    """Set a shop's current value directly."""

    square_id: int
    new_value: int

    def execute(self, state: GameState) -> None:
        square = state.board.squares[self.square_id]
        assert square.shop_current_value is not None
        square.shop_current_value = self.new_value
        if square.property_district is not None:
            _update_district_stock_value(state, square.property_district)


@register_event
@dataclass
class DebugGrantPropertyEvent(GameEvent):
    """Give a property to a player without payment."""

    player_id: int
    square_id: int

    def execute(self, state: GameState) -> None:
        player = state.get_player(self.player_id)
        square = state.board.squares[self.square_id]
        if square.property_owner is not None:
            old_owner = state.get_player(square.property_owner)
            old_owner.owned_properties.remove(self.square_id)
        square.property_owner = self.player_id
        if self.square_id not in player.owned_properties:
            player.owned_properties.append(self.square_id)
        if square.property_district is not None:
            _update_district_stock_value(state, square.property_district)


@register_event
@dataclass
class DebugRemovePropertyEvent(GameEvent):
    """Remove property ownership, returning it to unowned."""

    square_id: int

    def execute(self, state: GameState) -> None:
        square = state.board.squares[self.square_id]
        if square.property_owner is not None:
            owner = state.get_player(square.property_owner)
            owner.owned_properties.remove(self.square_id)
            square.property_owner = None
        if square.property_district is not None:
            _update_district_stock_value(state, square.property_district)


@register_event
@dataclass
class DebugSetStockEvent(GameEvent):
    """Set a player's stock quantity in a district directly."""

    player_id: int
    district_id: int
    quantity: int

    def execute(self, state: GameState) -> None:
        player = state.get_player(self.player_id)
        if self.quantity <= 0:
            player.owned_stock.pop(self.district_id, None)
        else:
            player.owned_stock[self.district_id] = self.quantity


# =============================================================================
# Helpers
# =============================================================================


def _pay_dividends(state: GameState, district_id: int, rent_amount: int) -> list[tuple[int, int]]:
    payouts = rent_dividends(state, district_id, rent_amount)
    for player_id, amount in payouts:
        state.get_player(player_id).ready_cash += amount
    return payouts


def rent_dividends(
    state: GameState, district_id: int | None, rent_amount: int
) -> list[tuple[int, int]]:
    """Calculate dividends from a rent payment to stockholders.

    20% of rent is split proportionally among all players holding stock
    in the district. Dividends are paid by the bank (new money).
    Returns list of (player_id, dividend_amount) for logging.
    """
    dividend_pool = int(rent_amount * 0.20)
    if district_id is None or dividend_pool <= 0:
        return []

    # Count total stock held in this district across all active players
    holdings: list[tuple[int, int]] = []  # (player_id, quantity)
    total_stock = 0
    for p in state.active_players:
        qty = p.owned_stock.get(district_id, 0)
        if qty > 0:
            holdings.append((p.player_id, qty))
            total_stock += qty

    if total_stock == 0:
        return []

    # Distribute proportionally
    payouts: list[tuple[int, int]] = []
    for player_id, qty in holdings:
        share = int(dividend_pool * qty / total_stock)
        if share > 0:
            payouts.append((player_id, share))

    return payouts


def _update_district_stock_value(state: GameState, district_id: int) -> None:
    """Recalculate the value component of a district's stock price.

    Value component = 4% of average shop value in district, rounded to nearest int.
    """
    total_value = 0
    num_shops = 0
    for sq in state.board.squares:
        if sq.property_district == district_id and sq.shop_current_value is not None:
            total_value += sq.shop_current_value
            num_shops += 1
    avg_value = total_value / num_shops if num_shops > 0 else 0
    state.stock.get_price(district_id).value_component = round(avg_value * 0.04)


def apply_pending_stock_fluctuations(state: GameState) -> list[tuple[int, int]]:
    """Apply pending stock fluctuation changes at end of turn.

    Returns list of (district_id, delta) for any changes made.
    """
    changes = []
    for sp in state.stock.stocks:
        if sp.pending_fluctuation != 0:
            sp.fluctuation_component += sp.pending_fluctuation
            changes.append((sp.district_id, sp.pending_fluctuation))
            sp.pending_fluctuation = 0
    return changes
