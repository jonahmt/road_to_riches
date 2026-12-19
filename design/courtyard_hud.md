# Courtyard board HUD geometry

Use an 880 × 495 game image. Each position below is the top left of the
window in pixels, followed by width × height. Text sizes in the client are
CSS font sizes. The original sizes are estimates from lettering and line
spacing. The web artwork, text, controls and engine rules remain specific to
this game.

## Evidence

- The local `.runtime/reviews/reference-comparison-2026-09-09/assets/reference-*.png`
  images show the turn announcement, action menu, die result, stop, payment
  and investment picker at 880 × 495. Their index gives recording times.
- Under `.runtime/experiments/fortune-street-graphics/.runtime/`,
  `trodain-comparison/dolphin/metadata.json` identifies a 60 Hz Dolphin 2407
  capture of ST7E01, slot 05. The adjacent frames are 780 × 448. Multiplying
  both axes by 880/780 and trimming about 5 px at the top and bottom aligns
  the common menu and roster with the 16:9 recording. The longer sequence
  lives under `.runtime/fortune-street-graphics/dolphin-comparison/turn-capture-unique/User/Dump/Frames`.
- The original layout tables in `fortune-street-ui-native/layouts` use a
  640 × 480 root. In `ui_game_003` the name pane is 20.79 units high, the
  portrait is 36 × 36 and the suit mark is roughly 17 × 15. In
  `ui_game_004` the asset window is 175 × 86 with 20-unit rows and a
  22.5-unit portrait. In `ui_game_002` the 304 × 32 shortcut window scales
  to 182.4 × 19.52. The frame measurements take precedence for final positions.
- The English board archive and `finance-ui-review/layout.py` provide another
  check on typography. Each BRLYT `txt1` section holds two big-endian floats
  at byte 100 for the native font width and height. The name in `ui_game_003`
  uses 17 × 20.8, the labels in `ui_game_004` and the shortcut in
  `ui_game_002` use 15 × 18.5. In `ui_game_013`, district text uses 18 × 22.1,
  value, price and capital labels use 15 × 18.5, and the corresponding
  amounts use 18 × 22.8. The web client uses its own fonts and line boxes.
  The original holdings layout in `ui_game_006` has a 54 × 66 quote and
  four 44 × 66 cells. The relative widths explain the larger first column.

## Turn and movement

| Screen | Original evidence | Courtyard at 880 × 495 |
| --- | --- | --- |
| Turn handoff | `reference-intro.png` at 40:46.6 shows a centered announcement near (150, 40), about 585 × 72 with 28 px text | The local or opponent turn banner occupies (150, 40), 581 × 72. Centered 28 px text. The camera and handoff duration remain unchanged. |
| First and later PRE_ROLL | `reference-menu.png` at 40:47.9 and frames 1313, 9500 and 10801 show five rows at (55, 29), about 245 × 165. Labels start at x ≈ 70, with 31 px pitch. Disabled choices retain their row. | (55, 28), 245 × 140 with four 31 px rows. All labels use 20 px type, starting at x ≈ 70. Our crests occupy the trailing edge. The disabled, highlighted and overview-return variants share this geometry. The web turn has no fifth Other action. |
| Manage shops | [10:06](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=606s) shows a replacement menu in the same box. Back is beside View board at (251, 435), 187 × 20. | The four existing shop actions replace the four turn actions. The first label begins at (70, 40) with 20 px type and 31 px pitch. Back occupies (251, 435), 187 × 20 with 15 px text. Escape also returns focus to Manage shops. |
| Overview | The menu and shortcut in frame 1313 establish the entry point. No matched full overview frame. | The active menu remains upper left. The existing 82° view clears the locator and four balances. The board camera and price presentation are unchanged. |
| Charge and release | Frame 1666 has a two-line instruction around (55, 29), 318 × 64. The spinning cube floats near (430, 184) over the pawn. Frame 1803 shows the release. | The 318 × 65 control at (55, 28) uses 20 px lettering and an 18 px Space cap. The charged cube has a 187 px height reference with a variable offset for its spinning corners. CPU casts have no input button. |
| Throw and result | Frame 1823 and `reference-dice.png` at 40:52.8 show an approximately 80 px face near (440, 330). Frame 9550 shows the CPU result. | The 74.75 px cube projects an 80.5 px face at (440, 330). The existing arc and bounces stay inside the board area. Reduced motion uses the static result. |
| Dock and travel | Frames 1837 and 1911 show the tilted cube in the upper left. Its front face spans roughly x = 80–161, y = 23–103. | The counter uses the same 80.5 px face centered at (122, 69). It remains head-on for readability. Movement, timing and the countdown are unchanged. |
| Direction and undo | Frames 1855 and 5621 show roughly 65 × 55 arrows beside the pawn. The latter shows a Back hint along the bottom. | The arrows occupy 66 × 56 before rotation. Captions use 15 px type below each arrow. The conditional undo chord sits on its gray arrow. The web board draws arrows only when paths are actionable. |
| Stop and undo | Frames 8406, 8410 and 8415 show the shop card arriving, then the question, then the two choices. `reference-stop.png` at 40:57.6 and frame 8583 show (55, 28), 318 × 45 over (55, 78), 245 × 80. | Identical settled dimensions with 20 px type. The current 360 ms landing delay remains. The choice panel contracts to 45 px when there is no undo. The buttons retain Stop here and Undo step. |
| Event die | No matched event roll frame. | The independent result is centered at (440, 257), about 75 px across. Its existing hold and fade never produce a movement counter. |

## Persistent HUD and shops

| Screen | Original evidence | Courtyard at 880 × 495 |
| --- | --- | --- |
| Full roster | `reference-menu.png` and `reference-stop.png` show (564, 266), 261 × 168. Each player occupies a 42 px band. | Same bounds across the turn, cast, path and shop inspection. Names and amounts are about 17 px. Longer amounts shrink to keep digits and commas inside the gold trim. The 35 px portrait sits left, 16 px suits at upper right and the two amounts below. The current-player mark sits outside the left edge. |
| Signed cash change | `reference-payment.png` at 41:01.2 shows about 82 × 32 bubbles to the left of the two affected rows. | Each animated change starts at 81 px minimum width with 18 px signed numerals, anchored to that player’s own row. Longer amounts expand left. |
| Locator | The map in `reference-menu.png` is near (60, 296), 137 × 138. Frame 1313 also shows a 186 × 20 shortcut underneath. | (60, 296), 138 × 138, with a 186 px wide label and 15 px text at y ≈ 434. It remains during the shop submenu. |
| Stop and inspection | The right panel in `reference-stop.png` shows district, shop, stars, value, price and capital at (600, 83), 225 × 177. Frame 8583 omits capital for an unowned shop. | Same footprint. The 19 px district and 16 px shop identifier occupy separate lines ending near x816 and x809. Labels end at x809 with 16 px type. Amounts at x816 use 19 px type with a 42 px row pitch. An owned shop also identifies the owner under the thumbnail. Manual inspection retains its close control. The four balances below stay fixed. |
| BUY_SHOP | Frame 9196 shows the same question and choice windows as stop. District holdings appear near (592, 18), 236 × 68. The right card stays in place. | Same two windows and card. Holdings sit above the card at (592, 18), 236 × 65. The certificate and four portraits sit above 16 px figures. Compact purchase cards use seat labels. The first choice includes cost. |
| FORCED_BUYOUT | No isolated reference was verified for this variant. | An opponent's shop opens on Pass for both the player and computer. Space declines unless the player moves to Buy. Unowned shops still default to Buy. The actual cost and current owner appear with the shop details. |
| Buyer ledger | Frame 9196 and `reference-picker.png` show approximately (645, 345), 180 × 89, with three right-aligned amounts. | (645, 345), about 180 × 89. The portrait and 17 px name top the ledger. Labels are 15 px and amounts 17 px. The ledger stays visible between order submission and the purchase presentation. |
| Bank invitation | [11:58–12:03](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=718s) shows the two windows over the full roster. | The bank uses the same 318 × 45 question and 245 × 80 choices. It retains the roster and map until acceptance. The settled die clears the corner during the offer, exchange and blocking receipts. The remaining steps return when walking resumes, without replaying the throw. Instant suit pickups preserve the counter. |
| Other squares | [9:28](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=568s) shows a right-hand 260 × 180 explanation at (565, 83), with a 19 px heading and 16 px description. | The existing manual detail button aligns at (565, 83), 260 px wide with a 19 px title. There is no automatic nonshop description in the web client. On other stops the title identifies the landing square. |

## Web controls and checks

No equivalent source frame was established for the following web features.

- The preview uses the camera’s reserved left rail. At this size the 19 px
  title starts in the upper-left scroll and the roster begins at (14, 82)
  with a 151 px width. Play match stays at bottom right with 20 px type.
  Joining uses a centered lower status panel with 16 px text. The connection
  error banner is centered 20% above the bottom, up to 440 px wide.
  The loader and WebGL error share the centered 24 px title and progress
  area. The retry control uses 19 px type.
- Camera, sound and zoom controls use 34 px buttons along the top right.
  The adjacent speed control uses a 12 px key label and a 16 px rate.
  Both groups move below the ledger during shop offers and turn handoff.
  The preview keeps its zoom column and a separate speed button.
- Ordinary status notices use a lower panel centered at 45% width with 16 px type.
  The panel shifts left during purchase and rises above Back in the shop
  submenu. Standalone trade outcomes use the centered receipt described in
  [Event windows](courtyard_presentations.md). The message queue and existing receipt suppression are unchanged.
- Narrow screens reflow the roster and controls. Desktop pixel dimensions
  provide reference targets for larger screens. The client keeps
  the current reduced-motion behavior and game clock.

Run `node --test tests/trodainHudGeometry.test.ts tests/trodainHud.test.ts tests/trodainInfo.test.ts tests/trodainDie.test.ts`
from `web/` to check the CSS dimensions, prompt states, panel contents and
die poses. The CSS test reads the desktop declarations through Vite. It
does not measure browser text wrapping, animations or occlusion. The
[gallery](trodain_parity.md) covers live layout and the
[event notes](courtyard_presentations.md) cover receipts and transitions.

## Roster and automatic turns

The roster reserves the leftmost suit slot for the illustrated Suit Yourself
card. A second or subsequent wild adds a count inside that slot. Spade,
heart, diamond and club keep their positions when wild cards change.
Cash can count through payments. The shared gold formatter displays any
amount that rounds to zero as `0`, including the last frame of a debt payment.
Worth always shows the current total and
only pulses in brightness while that player meets or exceeds the board's
target. The pulse stops on a drop below target and respects reduced motion.

For the [local playback protocol](technical.md), Court shows the computer's
prompt as an inert view. The server supplies the actual answer. Each menu
reconstructs a visible path from its normal opening selection to that answer.
The player cannot submit a choice on the computer's behalf. The browser
acknowledges completion automatically before the server applies the action.

The shared HUD covers turn choices, route arrows, stops, purchases and
Venture cells. The exchange and investment flows show the invitation,
cursor, quantity and confirmation, including the maximum when it is the
default. The exchange uses the same camera and music as human play.
The other decisions use the commerce and script widgets with the same
on-board selection highlights. All playback timers follow the game clock.

For a scripted die, the automatic windup lasts 700 ms, the throw 760 ms,
the result 1,000 ms and the fade 240 ms at normal speed. The movement
counter stays independent. Only after the fade can the script continue.
