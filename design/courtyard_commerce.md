# Courtyard commerce and board choices

The courtyard keeps selection on the 3D board. The browser presents the
server's offered shops, players, amounts and actions. It sends the same
responses as the other web views. No bids, matches, deadlines or choices
are generated from reference footage.

## Evidence and target geometry

Coordinates below are CSS pixels on an 880 × 495 playfield, measured from
the upper left. Widths and heights refer to the outer edges. They are design
targets, with room for font metrics and rounding. The video player chrome and
black bars are outside the playfield.

| Screen | Layout and evidence |
| --- | --- |
| `CHOOSE_SHOP_BUY` | Select an opponent's property on the board. Use the upper-left prompt at (55, 28), 318 wide, and the command strip near y=435 from [the trade picker at 10:11](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=611s). The amount step shows that shop, the two participants and an editable offer. The local sale screenshot below supplies the shop card dimensions. |
| `CHOOSE_SHOP_SELL` | Reuse the board picker for the seller's own shops. The buyer chooser is inferred from the three cursor anchors and 82 × 100 standard panels in `ui_game_031` plus sale messages 3097–3104. No buyer-selection frame was available. Place the three 85 × 103 panels at x=248, 333 and 417, y=164, with 33 px portraits and right-aligned stock, cash and total assets at y=211, 232 and 253. Place the shared labels near (140, 196). The asking price step uses the same card as a purchase. |
| `TRADE` | Partner selection adapts the buyer chooser with property counts under each eligible player. The offer and request steps retain the roster and locator with the existing actions along the bottom. [10:11–10:16](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=611s) shows a 318 × 65 prompt, then a taller prompt with a 245-wide menu. The project supports one or two shops on each side. Included shops remain individually removable. |
| `TRADE` terms | [10:36](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=636s) shows the prompt near (55, 28), panels at (146, 94) and (447, 94) each 285 × 149, terms near (344, 256) in a 191-wide column, and two balances at (644, 254), each 180 × 90. Each panel has a name, property strip, four right-aligned labels around 16 px and values around 18 px. The choices use a 31 px pitch. Additional Back and No Gold controls and projected cash remain available. |
| `ACCEPT_OFFER` | A trade uses the two panels and purse display. A single property uses the original local `finance-ui-review/user-references/offer.png` frame at 2:54 of *Fortune Street – Dragon Quest Tour in 28:54.40*. The prompt is at (55, 34), the choice column is 245 wide, the central price strip is about 252 × 48 above the shop summary, and a value multiple sits beside it. The final response omits Counter. |
| `COUNTER_PRICE` | Keep the original offer in view and place the editable response below the trade panels, or on the left for a single property. The signed adjustment retains its explanation. This editable control is browser-specific. |
| `CHOOSE_SHOP_AUCTION` | The owned-shop picker follows the same upper-left prompt and bottom controls as trade selection. No matching original auction-picker frame was available. |
| `AUCTION_BID` | The original local `user-references/auction.png` at 23:37 of *Fortune Street Playthrough Part 5 (Starship Mario)* shows the lot card around (97, 66), and bidders over a three-row balance table near (376, 313). Layout `ui_game_031d` has 74 × 66 bidder panes. The engine requests bids in player order, raising the minimum after each successful bid. The screen shows the current bidder's amount input, submit and skip. It omits the original countdown and rival bid bubbles. |
| `LIQUIDATION` | [40:59–41:06](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=2459s) shows the shortfall before the stock sale. Use a 318-wide question above a 248-wide two-choice strip, preserving the personal balance. The shop path uses the common board picker and the bank's quoted sale value. |
| `CANNON_TARGET` | Extracted `ui_game_030` has three 138 × 78 panes centered at x offsets −138, 0, 138, each with a 30 × 30 face and 128 × 19 text area. At 495/480 scale these become roughly 142 × 81 cards with 31 px portraits. Nested vertical offsets center the strip at 43.75% of the viewport height. Each button names its real target and square. |
| `VACANT_PLOT_TYPE` and `RENOVATE` | The English board messages 3268–3279 supply the build and renovation prompts. The building list follows ui_game_025 at (147,137), width 309 with a centered 19 px heading and 16 px labels starting at x161 on a 21 px pitch. Height follows the number of authorized buildings and the optional renovation Skip. |
| `SCRIPT_DECISION` | Use the server's prompt and ordered choices. The browser's scrollable left list supports arbitrary labels and typed values. There is no corresponding universal original-game layout. |
| `CHOOSE_ANY_SQUARE` | Keep the board cursor, prompt and existing confirmation controls. Use the trade selector's margins and reserve the center for navigation. |

## Implementation and limitations

During local AI turns, `AiActions.tsx` displays the same commerce widgets as
human play. The accepted response determines the selected options, property
sets and amounts. Intermediate cursor steps are reconstructed from the menu
order and the same WASD neighbors that a human can use. The playback uses
the game clock, keeps these controls inert and sends no player inputs.
Liquidation shows the asset choice first and then opens either the board
picker or the stock exchange. The server can apply the result after playback
acknowledgment. A timeout or disconnect releases the wait.

`web/src/trodain/Commerce.tsx` presents the cards, balances and portraits.
`App.tsx` retains the existing workflow and validation. The projected exchange
balance is incoming property value minus outgoing property value plus gold
received minus gold paid. Current purses show actual holdings and ready cash.
The auction excludes the seller and bankrupt players. A forced sale has
already reverted to the bank, so the seller is the current player.

The local evidence paths above are relative to
`.runtime/experiments/fortune-street-graphics/.runtime/`, including the
`finance-ui-review/` folder and its `special/source-parity.md`. The native pane
measurements come from reading the English board layout metadata with
`finance-ui-review/layout.py`. Neither the screenshots nor original assets are
shipped with these controls. Screen matches use the project's own portraits,
shop illustration, typography and palette. The responsive layout uses the
smaller of width/880 and height/495 for dimensions, keeping side margins tied
to the viewport. On narrow screens the offer, input and balances stack and
scroll. On phones the buyer and trade partner windows sit below the two
camera rows and speed control. At 880 × 495 the single-shop counter form
places the 16 px price label at y87, the 22 px input at (60, 110), and
the Send button at (60, 172). A separate line above Send carries the key
hint. The final response shows only Accept and Reject.

Use the development gallery to review intermediate states. The web tests
`trodainReview.test.ts`, `trodainCommerce.test.ts` and `trodainMenuKeys.test.ts`
cover the real App markup, transaction arithmetic, bidder filtering, exact
submissions and keyboard navigation. They do not compare rendered pixels.
