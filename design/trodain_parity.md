# Castle courtyard UI and motion comparison

This review compares selected sequences from NintendoMovies' [four-player
Castle Trodain recording](https://www.youtube.com/watch?v=mdQQH9CjDlE)
and local 60 Hz Wii captures (ST7E01, slot 05) with the playable web client.
The timestamps below refer to the recording. Frame numbers refer to the
local capture only. A human player's pause can change the apparent duration
of a menu or message.

## Stock orders and settlement

| Video | What happens on screen | Courtyard behavior |
| --- | --- | --- |
| [11:58–12:03](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=718s) | At the bank, Yes is selected over the undimmed board. All four balances remain visible. The district view opens next. | The offer keeps the roster and map. Accepting starts the exchange music. Back returns to the offer without submitting. |
| [12:03–12:21](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=723s) | Selecting C updates the bottom shops. The quantity replaces the map. The 22 shares cost 176G, leaving 4G. A centered receipt pauses play. | The same table stays visible while editing. The quantity starts at the affordable maximum. A successful trade shows the actual fill and total. |
| [41:03–41:06](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=2463s) | A 40G shortfall leads to an asset choice. Three shares at 14G leave 2G, with holdings falling from 40 to 37. The quote remains visible at 14G on both sides. | Liquidation starts at the smallest sale covering the shortfall, bounded by holdings. The player sees proceeds, cash, the quote and any remaining deficit. |
| [48:38–48:53](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=2918s) | The cursor can survey districts with zero holdings. A partial sale returns to the asset choice. The next sale defaults to nine shares at 7G against a 59G shortfall. | W/S can inspect every district. Only eligible orders can be placed. The previous choice disappears while awaiting a response. Resolved shortfalls clear stale notices. |
| [41:35–41:40](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=2495s) and [44:06–44:09](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=2646s) | A card drops C from 9G to 7G, costing a 59-share holder 118G. An investment raises A from 15G to 16G with no holders. | The separate market notice displays both prices and four outcomes, including empty holdings. The requested red and green arrows replace the recording's blue and orange. |

The purchase clip shows digit selection, temporary unaffordable quantities
and an 8G → 8G quote on 22 shares. The web counter retains A/D to adjust,
W/S for max/min and direct numeric entry. Invalid orders cannot be submitted.
Its projection follows our existing engine. Each order of at least ten shares
adds or subtracts `floor(current price / 16) + 1` at settlement, including
earlier pending changes in the preview. The order executes at the current
price. Neither the card drop nor the investment rise establishes the Wii
rule for a ten-share sale.

## Shop investment

1. [43:34–43:39](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=2614s)
   shows a stop, the investment offer and a board selector. The shop card
   includes value, rent and remaining capital. The holdings strip follows
   the highlighted district. The first amount is 090. The preview shows
   value 90 → 180, rent 11 → 33, capital 90 → 0 and shares 7 → 8.
2. [43:39–44:00](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=2619s)
   shows a return to selection, camera moves between properties and editing
   individual digits of a 235G maximum. The courtyard supports that sequence
   with Escape, WASD or Q/E, Space and digit editing. The maximum uses the
   server's spendable cash and capital. The district preview uses the same
   half-to-even rounding as the engine and excludes pending trade changes.
3. [44:00–44:09](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=2640s)
   shows the chosen shop, stars and two messages for a 100G investment.
   The second reports 126G rent and 135G remaining capital. In the client,
   two automatic two-second messages precede any stock change. The shop
   reveal uses the purchase camera and the game clock for both speeds
   above 1×.

## Scale

Desktop measurements use an 880 × 495 game image, excluding browser chrome.
Each pair gives width × height in pixels. Wii measurements are approximate
outer bounds. Web text sizes are CSS sizes, so different fonts can have
different visible heights. Compact layouts reflow to preserve controls.

| Element | Wii | Web | Web text or placement |
| --- | --- | --- | --- |
| Four-player roster | 261 × 168 | 261 × 168 | At (564, 266), names 16 px and balances 19 px |
| [Turn actions](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=2541s) | 245 × 165 | 245 × 150 | 20 px with 32 px row spacing, four actions versus five |
| Bank question and choices | 318 × 45 and 245 × 80 | 318 × 45 and 245 × 80 | 20 px, starting at (55, 28) |
| Order question | 320 × 65 | 322 × 65 | 20 px |
| Shares counter | 105 × 51 | 108 × 47 | Three digits by default |
| Transaction details | 270 × 162 | 270 × 165 | 16 px labels and 19 px amounts |
| District table | 340 × 200 | 340 × 200 | At (390, 120) |
| Price change and holdings | 490 × 98 and 486 × 95 | 490 × 98 and 485 × 94 | Upper center, four portraits below the quote |
| Investment prompt | 318 × 45 | 318 × 45 | At (55, 28) |
| Portfolio and shop | 236 × 68 and 225 × 174 | 236 × 68 and 225 × 172 | At (592, 18) and (600, 88) |
| Investment counter and comparison | 102 × 54 and 360 × 225 | 102 × 53 and 360 × 226 | Centered at x ≈ 440 |

## Other scenes and remaining differences

| Scene | Observation |
| --- | --- |
| [Turn handoff](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=704s) | The Wii lowers the camera for a named top banner and returns to the board. The web handoff stays in the same shot with a short lower caption. |
| Casting | The sample goes from release at frame 1803 to readable at 1823, docked at 1837 and route selection at 1855. The human web cast docks at the end of its 52 frames, about 300 ms later. The 58° board and 36° cast angles follow the reference. The web cast camera responds faster to a quick release. |
| Walking and stopping | A step from frame 5412 to 5420 matches the 133 ms web step. Pawns lean without a directional walk cycle. The Wii stop card, prompt and options appear over frames 8406–8415. The web prompt waits 360 ms and uses Yes/No. Suit collection stays instant by request. |
| [Two shops in one district](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=687s) | The centered ownership banner precedes the earlier shop and then the purchase. The web tour waits for human confirmation at each stop. AI tours have fixed timings. |
| [Rent payment](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=746s) | The recording shows a coin and signed bubbles next to the two balances. The web receipt combines rent, commissions and dividends. |
| Venture | Frames 9650, 9680 and 9720 show an 8 × 8 grid, selected number and illustrated card over the dim grid. Web selection and reveal use separate views. CPU turns skip the visible selector. |
| [Arcade](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=594s) and [negotiation](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=636s) | The recording has a separate three-reel scene and side-by-side trade terms. Web reels are gallery previews only. Trade terms use the existing shared transaction panel. |
| Endgame | The gallery covers the outcome screens. Code review found that standings sort by worth even when the declared winner is poorer. The engine checks victory on landing at the bank. The [design](gameplay.md) also describes victory under pass effects. No rule changes were made. |

## Reproducing the checks

Open `/trodain-review.html?audit` in the development client and choose
**Run checks**. A single preview cycles through 49 examples and eight
interactions at 1440 × 688, 1280 × 720, 1024 × 600, 844 × 390 and 390 × 844.
The checks measure text intersections, offscreen text and hidden control
centers in the active interface. They caught a clipped counteroffer action
and stepper arrows touching the share digits. They cannot detect every
transient animation, 3D occlusion or arbitrary player name.

The gallery is isolated from matches. In `?screen=SELL_STOCK`, compare 9
and 10 shares at 124G. The quote changes from 124G → 124G to 124G → 116G
while proceeds rise from 1,116G to 1,240G. In `?screen=INVEST`, accept,
inspect the first amount, go back and cycle to another shop. Check all
four values again before submitting.

Separate WebSocket runs exercised actual mutations and acknowledgments.
One human sold the final ten shares at 5G, bought ten at 8G and invested
60G. The investment moved its district from 12G to 13G before the two
deferred changes of 5G → 4G and 8G → 9G. A separate AI investment spent
95G from a 46G balance, sold ten shares at 5G and finished with 1G. No
human confirmation was needed for the AI receipts.
