import type { InputRequestType } from "../protocol";

// Keep the view switch exhaustive. A new server decision must have a renderer.
export const screens = {
  PRE_ROLL:"hud", CHOOSE_PATH:"hud", CONFIRM_STOP:"hud",
  BUY_SHOP:"hud", FORCED_BUYOUT:"hud", INVEST:"hud",
  BUY_STOCK:"hud", SELL_STOCK:"hud", CHOOSE_VENTURE_CELL:"hud",
  CHOOSE_SHOP_BUY:"offer", CHOOSE_SHOP_SELL:"offer", ACCEPT_OFFER:"offer",
  COUNTER_PRICE:"offer", TRADE:"exchange", AUCTION_BID:"auction",
  CHOOSE_SHOP_AUCTION:"picker", CHOOSE_ANY_SQUARE:"picker",
  LIQUIDATION:"liquidation", SCRIPT_DECISION:"event",
  VACANT_PLOT_TYPE:"construction", RENOVATE:"construction", CANNON_TARGET:"cannon",
} as const satisfies Record<InputRequestType,string>;
