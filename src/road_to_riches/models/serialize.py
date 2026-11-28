"""Serialization/deserialization for game state models.

Converts GameState and its children to/from plain dicts for wire transport.
Uses a simple recursive approach rather than dataclasses.asdict() to handle
enums, tuples, and custom types cleanly.
"""

from __future__ import annotations

from copy import deepcopy

from road_to_riches.models.board_state import (
    BoardState,
    PromotionInfo,
    SquareInfo,
    SquareStatus,
    Waypoint,
)
from road_to_riches.models.game_state import GameState
from road_to_riches.models.player_state import PlayerState, PlayerStatus
from road_to_riches.models.square_type import SquareType
from road_to_riches.models.stock_state import StockPrice, StockState
from road_to_riches.models.suit import Suit
from road_to_riches.models.venture_deck import VentureCard, VentureDeck
from road_to_riches.models.venture_grid import GRID_SIZE, VentureGrid


def game_state_to_dict(state: GameState) -> dict:
    d = {
        "current_player_index": state.current_player_index,
        "board": _board_to_dict(state.board),
        "stock": _stock_to_dict(state.stock),
        "players": [_player_to_dict(p) for p in state.players],
    }
    if state.venture_deck is not None:
        d["venture_deck"] = _venture_deck_to_dict(state.venture_deck)
    if state.venture_grid is not None:
        d["venture_grid"] = _venture_grid_to_dict(state.venture_grid)
    return d


def game_state_from_dict(d: dict) -> GameState:
    venture_deck = None
    if "venture_deck" in d:
        venture_deck = _venture_deck_from_dict(d["venture_deck"])
    venture_grid = None
    if d.get("venture_grid") is not None:
        venture_grid = _venture_grid_from_dict(d["venture_grid"])
    return GameState(
        board=_board_from_dict(d["board"]),
        stock=_stock_from_dict(d["stock"]),
        players=[_player_from_dict(p) for p in d["players"]],
        current_player_index=d["current_player_index"],
        venture_deck=venture_deck,
        venture_grid=venture_grid,
    )


# --- Board ---


def _board_to_dict(board: BoardState) -> dict:
    return {
        "max_dice_roll": board.max_dice_roll,
        "target_networth": board.target_networth,
        "max_bankruptcies": board.max_bankruptcies,
        "num_districts": board.num_districts,
        "starting_cash": board.starting_cash,
        "current_layout": board.current_layout,
        "layouts": {str(k): deepcopy(v) for k, v in board.layouts.items()},
        "promotion_info": {
            "base_salary": board.promotion_info.base_salary,
            "salary_increment": board.promotion_info.salary_increment,
            "shop_value_multiplier": board.promotion_info.shop_value_multiplier,
            "comeback_multiplier": board.promotion_info.comeback_multiplier,
        },
        "squares": [_square_to_dict(sq) for sq in board.squares],
    }


def _board_from_dict(d: dict) -> BoardState:
    pi = d["promotion_info"]
    return BoardState(
        max_dice_roll=d["max_dice_roll"],
        target_networth=d["target_networth"],
        max_bankruptcies=d["max_bankruptcies"],
        num_districts=d["num_districts"],
        starting_cash=d.get("starting_cash", 1500),
        current_layout=d.get("current_layout", 0),
        layouts={int(k): deepcopy(v) for k, v in d.get("layouts", {}).items()},
        promotion_info=PromotionInfo(
            base_salary=pi["base_salary"],
            salary_increment=pi["salary_increment"],
            shop_value_multiplier=pi["shop_value_multiplier"],
            comeback_multiplier=pi["comeback_multiplier"],
        ),
        squares=[_square_from_dict(sq) for sq in d["squares"]],
    )


def _square_to_dict(sq: SquareInfo) -> dict:
    return {
        "id": sq.id,
        "position": list(sq.position),
        "type": sq.type.value,
        "waypoints": [{"from_id": wp.from_id, "to_ids": wp.to_ids} for wp in sq.waypoints],
        "statuses": [
            {"type": s.type, "modifier": s.modifier, "remaining_turns": s.remaining_turns}
            for s in sq.statuses
        ],
        "property_owner": sq.property_owner,
        "property_district": sq.property_district,
        "shop_base_value": sq.shop_base_value,
        "shop_base_rent": sq.shop_base_rent,
        "shop_current_value": sq.shop_current_value,
        "suit": sq.suit.value if sq.suit else None,
        "checkpoint_toll": sq.checkpoint_toll,
        "vacant_plot_options": [option.value for option in sq.vacant_plot_options],
        "backstreet_destination": sq.backstreet_destination,
        "doorway_destination": sq.doorway_destination,
        "switch_next_state": sq.switch_next_state,
        "custom_vars": sq.custom_vars,
    }


def _square_from_dict(d: dict) -> SquareInfo:
    return SquareInfo(
        id=d["id"],
        position=tuple(d["position"]),
        type=SquareType(d["type"]),
        waypoints=[Waypoint(from_id=wp["from_id"], to_ids=wp["to_ids"]) for wp in d["waypoints"]],
        statuses=[
            SquareStatus(
                type=s["type"],
                modifier=s["modifier"],
                remaining_turns=s["remaining_turns"],
            )
            for s in d.get("statuses", [])
        ],
        property_owner=d.get("property_owner"),
        property_district=d.get("property_district"),
        shop_base_value=d.get("shop_base_value"),
        shop_base_rent=d.get("shop_base_rent"),
        shop_current_value=d.get("shop_current_value"),
        suit=Suit(d["suit"]) if d.get("suit") else None,
        checkpoint_toll=d.get("checkpoint_toll", 0),
        vacant_plot_options=[SquareType(option) for option in d.get("vacant_plot_options", [])],
        backstreet_destination=d.get("backstreet_destination"),
        doorway_destination=d.get("doorway_destination"),
        switch_next_state=d.get("switch_next_state"),
        custom_vars=d.get("custom_vars", {}),
    )


# --- Stock ---


def _stock_to_dict(stock: StockState) -> dict:
    return {
        "stocks": [
            {
                "district_id": sp.district_id,
                "value_component": sp.value_component,
                "fluctuation_component": sp.fluctuation_component,
                "pending_fluctuation": sp.pending_fluctuation,
            }
            for sp in stock.stocks
        ]
    }


def _stock_from_dict(d: dict) -> StockState:
    return StockState(
        stocks=[
            StockPrice(
                district_id=sp["district_id"],
                value_component=sp["value_component"],
                fluctuation_component=sp.get("fluctuation_component", 0),
                pending_fluctuation=sp.get("pending_fluctuation", 0),
            )
            for sp in d["stocks"]
        ]
    )


# --- Player ---


def _player_to_dict(p: PlayerState) -> dict:
    return {
        "player_id": p.player_id,
        "position": p.position,
        "from_square": p.from_square,
        "ready_cash": p.ready_cash,
        "level": p.level,
        "suits": {s.value: count for s, count in p.suits.items()},
        "owned_properties": list(p.owned_properties),
        "owned_stock": {str(k): v for k, v in p.owned_stock.items()},
        "statuses": [
            {"type": s.type, "modifier": s.modifier, "remaining_turns": s.remaining_turns}
            for s in p.statuses
        ],
        "bankrupt": p.bankrupt,
    }


def _player_from_dict(d: dict) -> PlayerState:
    return PlayerState(
        player_id=d["player_id"],
        position=d["position"],
        from_square=d.get("from_square"),
        ready_cash=d["ready_cash"],
        level=d.get("level", 1),
        suits={Suit(k): v for k, v in d.get("suits", {}).items()},
        owned_properties=list(d.get("owned_properties", [])),
        owned_stock={int(k): v for k, v in d.get("owned_stock", {}).items()},
        statuses=[
            PlayerStatus(
                type=s["type"],
                modifier=s["modifier"],
                remaining_turns=s["remaining_turns"],
            )
            for s in d.get("statuses", [])
        ],
        bankrupt=d.get("bankrupt", False),
    )


# --- Venture Deck ---


def _venture_deck_to_dict(deck: VentureDeck) -> dict:
    return {
        "cards": {
            str(cid): {
                "card_id": c.card_id,
                "name": c.name,
                "description": c.description,
                "script_path": c.script_path,
            }
            for cid, c in deck.cards.items()
        },
        "remaining": deck.remaining,
        "full_deck": deck.full_deck,
    }


def _venture_deck_from_dict(d: dict) -> VentureDeck:
    cards = {
        int(cid): VentureCard(
            card_id=c["card_id"],
            name=c["name"],
            description=c["description"],
            script_path=c["script_path"],
        )
        for cid, c in d["cards"].items()
    }
    return VentureDeck(
        cards=cards,
        remaining=d["remaining"],
        full_deck=d["full_deck"],
    )


# --- Venture Grid ---


def _venture_grid_to_dict(grid: VentureGrid) -> dict:
    return {"cells": [row.copy() for row in grid.cells]}


def _venture_grid_from_dict(d: dict) -> VentureGrid:
    # Older snapshots can omit the grid or contain only some of its cells.
    # Retain every valid claim at its original coordinate.
    grid = VentureGrid()
    rows = d.get("cells") if isinstance(d, dict) else None
    if isinstance(rows, list):
        for row_index, row in enumerate(rows[:GRID_SIZE]):
            if isinstance(row, list):
                for col_index, owner in enumerate(row[:GRID_SIZE]):
                    if type(owner) is int and owner >= 0:
                        grid.cells[row_index][col_index] = owner
    return grid
