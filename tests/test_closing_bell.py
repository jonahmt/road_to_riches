"""Closing Bell goes through the ordinary investment and market settlement."""

from unittest.mock import create_autospec

import pytest

from road_to_riches.board import load_board
from road_to_riches.engine.game_loop import GameConfig, GameLoop, PlayerInput
from road_to_riches.engine.property import max_capital
from road_to_riches.events.event import GameEvent
from road_to_riches.events.game_events import InvestInShopEvent
from road_to_riches.events.turn_events import PassActionEvent, StopActionEvent
from road_to_riches.models.game_state import GameState
from road_to_riches.models.player_state import PlayerState
from road_to_riches.models.square_type import SquareType

BELL_ID = 10
SHOP_ID = 1
UNSTOCKED_SHOP_ID = 6


@pytest.fixture
def loop() -> GameLoop:
    board_path = "boards/test_board.json"
    board, stock = load_board(board_path)
    board.squares[BELL_ID].type = SquareType.CLOSING_BELL
    players = [
        PlayerState(player_id=0, position=BELL_ID, ready_cash=1500, owned_stock={0: 1}),
        PlayerState(player_id=1, position=0, ready_cash=1500),
    ]
    for square_id in (1, 2, 4, 6):
        board.squares[square_id].property_owner = 0
        players[0].owned_properties.append(square_id)
    capped_shop = board.squares[2]
    capped_shop.shop_current_value += max_capital(board, capped_shop)
    state = GameState(board=board, stock=stock, players=players)
    return GameLoop(
        GameConfig(board_path=board_path, num_players=2),
        create_autospec(PlayerInput, instance=True),
        saved_state=state,
    )


def land(loop: GameLoop, square_id: int) -> None:
    loop.state.current_player.position = square_id
    loop._execute_event(StopActionEvent(player_id=0, square_id=square_id))
    while not loop.pipeline.is_empty:
        event = loop.pipeline.process_next(loop.state)
        loop._dispatch(event)


@pytest.mark.parametrize(("square_id", "bonus_shares"), [(BELL_ID, 9), (SHOP_ID, 0)])
def test_999_investment_uses_normal_price_calculation_and_presents_bonus(
    loop, square_id, bonus_shares
):
    loop.input.choose_investment.return_value = [SHOP_ID, 999]
    player = loop.state.current_player
    shop = loop.state.board.squares[SHOP_ID]
    price = loop.state.stock.get_price(0)
    before = price.current_price
    property_value = shop.shop_current_value

    land(loop, square_id)

    assert (player.ready_cash, shop.shop_current_value) == (501, property_value + 999)
    assert player.owned_stock == {0: 1 + bonus_shares}
    assert price.pending_fluctuation == 0
    result = loop.input.present.call_args.args[1]
    assert result.presentation_type == "stock_price_changed"
    assert result.data["cause_event"] == "InvestInShopEvent"
    assert result.data["old_price"] == before
    assert result.data["new_price"] == price.current_price > before
    assert result.data.get("bonus_shares", 0) == bonus_shares
    assert result.data["holdings"][0] == {
        "player_id": 0,
        "quantity": 1 + bonus_shares,
        "value_change": (1 + bonus_shares) * price.current_price - before,
    }
    event = next(
        entry.event for entry in loop.pipeline.history if isinstance(entry.event, InvestInShopEvent)
    )
    restored = GameEvent.from_dict(event.to_dict())
    assert restored.to_dict() == event.to_dict()


def test_bell_only_prompts_on_landing_and_limits_the_standard_investment_targets(loop):
    loop.input.choose_investment.return_value = None
    loop._execute_event(PassActionEvent(player_id=0, square_id=BELL_ID))
    loop.input.choose_investment.assert_not_called()

    land(loop, BELL_ID)

    assert loop.input.choose_investment.call_args.args[2] == [
        {
            "square_id": SHOP_ID,
            "current_value": 200,
            "max_capital": 999,
            "district": 0,
            "bonus_share_step": 100,
        },
        {
            "square_id": 4,
            "current_value": 180,
            "max_capital": 900,
            "district": 0,
            "bonus_share_step": 100,
        },
    ]
    assert loop.state.current_player.owned_stock == {0: 1}
    loop.input.present.assert_not_called()


@pytest.mark.parametrize(
    "response",
    [[UNSTOCKED_SHOP_ID, 100], [2, 100], [SHOP_ID, 0], [SHOP_ID, 1000], [SHOP_ID, 100.5]],
)
def test_rejected_closing_bell_response_leaves_cash_shop_and_shares_unchanged(loop, response):
    loop.input.choose_investment.return_value = response

    land(loop, BELL_ID)

    assert loop.state.current_player.ready_cash == 1500
    assert loop.state.current_player.owned_stock == {0: 1}
    assert loop.state.board.squares[SHOP_ID].shop_current_value == 200
    loop.input.present.assert_not_called()


def test_vanilla_investment_keeps_higher_cap_and_does_not_require_shares(loop):
    player = loop.state.current_player
    player.owned_stock.clear()
    loop.input.choose_investment.return_value = (SHOP_ID, 1000)

    land(loop, SHOP_ID)

    eligible = loop.input.choose_investment.call_args.args[2]
    assert UNSTOCKED_SHOP_ID in {shop["square_id"] for shop in eligible}
    assert player.ready_cash == 500
    assert loop.state.board.squares[SHOP_ID].shop_current_value == 1200
    assert player.owned_stock == {}


def test_bonus_uses_actual_capital_increase(loop):
    shop = loop.state.board.squares[SHOP_ID]
    shop.shop_current_value += max_capital(loop.state.board, shop) - 199
    event = InvestInShopEvent(player_id=0, square_id=SHOP_ID, amount=999, bonus_share_step=100)

    loop._execute_event(event)

    assert loop.state.current_player.ready_cash == 1301
    assert loop.state.current_player.owned_stock == {0: 2}
    assert loop.input.present.call_args.args[1].data["bonus_shares"] == 1


def test_bonus_still_presented_if_the_price_stays_the_same(loop):
    price = loop.state.stock.get_price(0)
    shops = [square for square in loop.state.board.squares if square.property_district == 0]
    price.value_component = round(
        (sum(shop.shop_current_value for shop in shops) + 100) / len(shops) * 0.04
    )
    loop.input.choose_investment.return_value = (SHOP_ID, 100)

    land(loop, BELL_ID)

    receipt = loop.input.present.call_args.args[1]
    assert receipt.data["old_price"] == receipt.data["new_price"] == price.current_price
    assert receipt.data["bonus_shares"] == 1
    assert receipt.data["holdings"][0]["value_change"] == price.current_price


def test_investment_below_100_spends_gold_without_awarding_shares(loop):
    player = loop.state.current_player
    loop.input.choose_investment.return_value = (SHOP_ID, 99)

    land(loop, BELL_ID)

    assert player.ready_cash == 1401
    assert player.owned_stock == {0: 1}
    assert "bonus_shares" not in loop.input.present.call_args.args[1].data


def test_no_eligible_shop_means_no_investment_prompt(loop):
    player = loop.state.current_player
    player.owned_stock.clear()

    land(loop, BELL_ID)

    loop.input.choose_investment.assert_not_called()
    loop.input.present.assert_not_called()
