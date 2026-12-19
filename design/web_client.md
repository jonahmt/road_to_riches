# Web Client Design

This document records the initial web-client decisions for the first playable
browser review build. The goal is a clean, functional base UI that connects to a
local Road to Riches server and can grow into the cozier, more characterful
Fortune Street-like presentation later.

## Product Direction

* The mood should be cozy and board-game-like, with room for fantasy or real
  world location backgrounds such as cities, island chains, or sky fortresses.
* The first implementation uses a temporary styled backdrop. Later boards should
  be able to provide actual background image assets without changing the network
  or game-state model.
* Static UI elements should feel modern, crisp, and readable: white text on dark
  panels, restrained borders, and compact controls.
* The default board at `/` uses colored circular tokens. The
  [Castle Trodain courtyard](#playable-castle-trodain-courtyard) at `/trodain`
  uses four animated 3D characters.

## Stack

The first web client uses React, TypeScript, and Vite in a new `web/` directory.

Reasons:

* React fits the stateful prompt, log, board, and inspector UI without imposing a
  backend framework.
* TypeScript gives the WebSocket protocol a typed boundary that mirrors
  `src/road_to_riches/protocol.py` and `models/serialize.py`.
* Vite keeps local iteration fast and isolated from the Python package.

Package versions were checked from the npm registry on 2026-07-02 before the
scaffold was written:

* `react` / `react-dom`: 19.2.7
* `vite`: 8.1.3
* `@vitejs/plugin-react`: 6.0.3
* `typescript`: 6.0.3

## Scope of the First Review Build

The first browser client connects to a local server started separately:

```bash
python -m road_to_riches server --board boards/test_board.json --humans 1 --ai 3
cd web
pnpm install
pnpm dev
```

It intentionally does not implement the lobby first. Default server mode already
assigns the connecting browser to the human player slot and starts once the AI
slots connect.

The initial UI includes:

* connection controls for `ws://localhost:8765`
* live board rendering from `state_sync`
* square details and player summaries
* server log display with retraction support
* dice status
* save and sync buttons
* direct controls for common prompts such as pre-roll, path choice, stop/undo,
  shop purchase, stock buy/sell, investment, auction amount, and several simple
  option-selection prompts
* raw response fallback for prompts that still need custom UI

After the first geometry review, the browser UI moved from a review/debug shell
to a first player-facing shell. Normal play now treats the board as the primary
surface, with a compact player HUD, a turn summary, a focused action panel, and
square details for the selected or assigned-player square. Server status, game
ID, raw prompt JSON, save/sync/disconnect controls, the complete message log,
and the raw response fallback are hidden in a collapsible Tools panel. This keeps
local backend operation available during development without making transport
details part of the ordinary player experience.

The player-facing shell uses the full-screen interactive layout exclusively. Its
board fills the entire viewport and all HUD surfaces overlay the board: the
players form a compact four-row stack in the lower-right, contextual actions
occupy the upper-right, the latest turn/event status is a compact upper-center
toast, match identity and tools sit upper-left, square details sit lower-left,
and camera controls remain lower-left beneath the details. Overlay panels use
translucent dark surfaces so board state stays visible around them.

A fixed lower-left minimap shows the entire board independently of camera pan
and zoom. Every board square uses the same four-coordinate-unit footprint as a
full board tile, so neighboring path squares share edges instead of appearing as
disconnected dots. Ordinary shops, undeveloped vacant plots, and the checkpoint
or tax-office properties built on vacant plots all use the same shop-like minimap
treatment: the existing ownership-based fill with a border in the square's
district color. Every other square uses a black background and white border. When
finished production SVG art exists, the tile centers a label-free miniature of
that same icon; unfinished types retain the black-and-white shell without
temporary type colors until their art is selected. Minimap tile rectangles are
inset by half their stroke width so adjacent borders meet edge-to-edge at the
shared tile boundary without painting over one another. Each active player is
represented by a bordered player-color marker at their
authoritative position; the current player receives a stronger ring. Direction
arrows are intentionally deferred. Unowned minimap shops use one neutral medium
grey rather than district colors; after purchase, the square switches to its
owner's player color. The full board tiles do not render square
IDs. Unowned shops retain their centered purchase value, while owned shops use
the owner's solid color across the main tile and place only current rent in a
flat black bar across the lower third. The rent bar is tall enough to hold the
large value with optical vertical centering. Its sides and rounded bottom edge
extend beneath the tile's foreground border, leaving no ownership-color seam
between the black bar and border. Ordinary board tiles do not use
individual drop shadows, because shadows at a shared edge make SVG paint order
read as one adjacent square sitting above another; hover remains a flat
brightness change, while semantic district-event glows remain available. Every
tile border is a thicker final paint layer above its labels, icons, and rent bar;
the inset selection outline is the only layer above it. District borders use a
dedicated darker palette that never duplicates any player ownership color.

An owned shop with an authoritative `closed` status reuses the Take a Break
crescent in the otherwise empty upper portion of its tile and pairs it with the
largest remaining status duration plus a singular/plural turn label. The shop
stays visually owned, but its rent amount changes from white to neutral grey to
show that landing there will not pay rent. If closed statuses overlap, the
longest remaining duration is displayed because the shop reopens only after
every closed status expires. The minimap keeps its compact ownership treatment
without adding this status badge.

The retired Classic layout, its header toggle, persisted layout preference, and
URL override are not part of the client. The action panel occupies the
upper-right before a roll and
for landing/management prompts, while the die is absent. From roll submission
through `CHOOSE_PATH`, the action panel becomes hidden and a large die appears
in the upper-left with its original roll and remaining-move count. Its linear
dimensions are twice the earlier Immersive die, giving it four times the area.
The complete game header, including match identity, summary, and Tools control
or open Tools drawer, temporarily hides during this phase so the die is the only
element in its corner. WASD movement remains active while its visual path buttons
are hidden. When the backend sends `CONFIRM_STOP` at the final square, the die
remains visible and a dedicated upper-right panel appears with explicit `Stop
Here` and, when available, `Undo Step` controls. Once the roll resolves, the die
leaves, the full header and any previously requested Tools drawer return, and
the next contextual action returns without moving the board.

Passing the bank with all four suits opens a full-screen promotion ceremony.
The backend emits a blocking `promotion_completed` presentation request
containing the promoted player, previous and next levels, base salary, level
bonus, shop value bonus, comeback bonus, total salary, and resulting ready cash.
The browser renders all four colored suit icons without visible suit-name
captions; the grouped icons retain a complete accessible name for screen
readers. It also renders an animated level transition and the full salary
breakdown. The ceremony has no rotating/radiating gold-ray layer, and the final
total salary is substantially larger than every component amount because it is
the primary result. Only the promoted player's assigned client can continue the
ceremony; other clients see a read-only waiting state. The server does not
process the bank's stock opportunity, continued movement, or any later gameplay
until the owning client acknowledges the presentation.

Paying rent to another player's shop opens a centered blocking payment overlay
above the still-visible board. Its primary card shows payer → shop owner, the
final rent amount, and the shop square. When the backend reports one or more
stock dividend payouts, a second card appears beneath it with the district and
one dedicated payout slot per player; players without a payout keep their slot
and display `0`. With no dividends, the second card is omitted so routine
payments stay compact. Payment surfaces use flat translucent fills without
gradients. While the overlay is active, the normal lower-right player HUD rises
above the backdrop and shows speech-bubble cash deltas: rent is subtracted from
the payer, added to the owner, and any dividend is added to its recipient. When
one player receives both rent and a dividend, the HUD combines them into one
net positive amount. A burst of borderless gold coin circles flies out from the
payer's player token on the board and fades away. The particle layer remains
above the payment shade so its board-token origin stays legible while the
presentation is active. The number of circles follows an uncapped
logarithmic curve based on the final authoritative rent, so increasingly large
payments keep producing more coins without particle counts growing fast enough
to stall practical game values. Reduced-motion clients receive one stationary
coin fade instead of the traveling burst. Only the payer may continue with
click, Enter, or Space;
observers wait for that player, and gameplay remains paused until the server
resolves the presentation.

An authoritative `stock_price_changed` presentation temporarily reframes the
board around the average position of the changed district's shop squares while
the camera is in Follow mode. It keeps the player's current Follow zoom,
uses the standard cubic automatic-camera transition, and does not move a player
who is already using Free Cam. All shop tiles in that district begin a pulsing
district-colored glow immediately; after the camera's 360-millisecond move, the
flat stock-change card appears with a 440-millisecond client-side delay. The card
shows district, old → new price, and stable per-player slots containing shares
held and the resulting holding-value gain or loss. The presentation owner
continues with click, Enter, or Space, after which Follow mode eases back to the
active player. Immediate and deferred backend changes share this exact client
sequence; timing is presentation-only and never sent by the backend.
The overlay uses a translucent shade without backdrop blur, so the reframed and
highlighted district remains legible behind the card.

Venture-card scripts can pause on a generic `SCRIPT_DECISION` prompt containing
a player-facing question and an ordered mapping of labels to arbitrary
JSON-compatible response values. The browser renders those labels as compact
choice cards and submits the selected value unchanged, allowing the script
generator to resume and branch without exposing protocol JSON or requiring the
Tools panel. Empty or malformed option payloads remain visible as an invalid
event state rather than inventing a response. `CHOOSE_ANY_SQUARE` remains a
separate direct-board workflow for script decisions that require a location.

The player-facing log is deliberately reduced to a single latest-event ticker.
The full backend/presentation log remains available in Tools for debugging and
review, but it should not be treated as the main game UI.

Each player HUD displays suits as four dedicated vector-icon slots in a stable
Spade, Heart, Diamond, Club order instead of an `x/4` count. An owned suit uses
its established suit color; a missing suit keeps its position as a faint neutral
placeholder. Suit ownership changes therefore never cause the other icons to
shift, and the full owned/missing state is exposed as an accessible label.

When an authoritative `CollectSuitEvent` actually adds a suit, the backend first
refreshes the state and then emits a transient `suit_collected` UI notification
with the player, suit, and source square. The browser lifts the raw, borderless
suit silhouette from that square, enlarges and holds it over the same square,
then flies it directly into the matching slot in that player's HUD and pulses
the destination. The effect has
no card, panel, label, ring, or particle treatment. A wild collection uses the
established Suit Yourself wild symbol and targets the complete suit bank. Duplicate
standard suits do not replay the effect, reconnect snapshots do not replay it,
and queued collections play in order without blocking ordinary game input.
Reduced-motion clients receive the same source-square confirmation without travel,
rotation, or destination scaling.

Active Boon and Boom commission statuses appear immediately beside the affected
player's name in the HUD. Each active commission status contributes one small
copy of the established regular Boon star: Boon's 20% commission uses the same
yellow as the Boon board icon, while Boom's 50% commission uses the selected
reddish-orange Boom color. The indicator is derived only from authoritative
player statuses, exposes the effect percentage and remaining duration to
assistive technology, supports
stacked effects without merging them, and disappears when its status expires.

Normal board movement in the browser is controlled with WASD rather than by
selecting path buttons in the side panel. The backend still owns all movement
validation and sends the same `CHOOSE_PATH` / `CONFIRM_STOP` prompts; the web
client maps WASD directions onto the prompt's current square, destination
positions, and undo position, then submits the ordinary `input_response`.
Diagonal choices may use two-key chords such as W+A. Clickable prompt controls
remain as accessibility and fallback affordances, but they are not the primary
movement interaction. Simple non-movement prompts may use the same key-target
surface where it is unambiguous, such as A to decline and D to confirm. The
final `CONFIRM_STOP` prompt deliberately ignores WASD input and is always
resolved through its explicit `Stop Here` or, when available, `Undo Step`
pointer controls; it is never treated as an automatic movement decision.

## Architecture

The web client treats the Python backend as the source of truth.

* `web/src/protocol.ts` mirrors the JSON messages and serialized state shape.
* `web/src/useGameClient.ts` owns the WebSocket, message routing, current player
  assignment, game id, logs, dice state, pending prompt, and ordered presentation
  queue.
* `web/src/App.tsx` renders the application shell and prompt controls.
* `web/src/promptMetadata.ts` owns prompt titles and help text as pure,
  independently tested protocol-to-copy mapping. New prompt types should add
  specialized copy there instead of extending the application shell.
* `web/src/styles.css` owns the first visual system.

Browser-rendered money amounts use locale-grouped, rounded numeric text without
a `G` suffix. Semantic labels such as Ready Cash, Rent, Stock price, and Gold
terms continue to identify what each value means, and this presentation rule
does not alter the authoritative numeric protocol values.

`boards/all_square_types.json` is the canonical visual showcase fixture for the
web board. It uses one connected perimeter loop containing exactly one instance
of every `SquareType`, including types whose gameplay remains unimplemented, so
UI work can inspect complete square coverage without treating the fixture as a
game-balance baseline.

The board renderer is deliberately data-driven. Squares are placed from backend
`SquareInfo.position`, and player tokens are layered by current square. The
player-facing board does not render waypoint/path guide lines during normal play;
movement choices are handled through the current input prompt and keyboard
mapping. Future location backgrounds, tile art, movement animation, and
sprite/3D character layers should sit behind or above this board scene rather
than replacing the protocol model.

Every SVG-based square uses the shared fitted uppercase label at the top of its
tile, with its primary icon centered in the remaining space below. Describing a
square as showing "just" one icon excludes secondary imagery; it does not remove
this label hierarchy.

Board tiles use the same coordinate contract as board JSON. A square centered at
`[x, y]` renders as a 4 by 4 board-unit tile, from `x - 2` to `x + 2` and
`y - 2` to `y + 2`. The browser renderer preserves a uniform scale for both axes
so adjacent square centers 4 units apart produce touching tile borders instead
of stretched rectangular cards. SVG strokes are inset by half the border width
so the painted border stays inside that 4 by 4 footprint; adjacent borders
should touch at their outer painted edges without overlapping. This keeps the
board geometry stable for later background art, movement paths, and token
animation.

Shop squares use the selected "06 Arcade Tile" visual direction with one bold
white amount and no square ID or additional label. An unowned shop shows only
its current purchase price; an owned shop shows only its current payable rent.
Ownership remains visible through the translucent tint of the owner's player
color across the tile background, while the border remains the district color.
Unowned and non-property squares keep the neutral dark tile background. Built
checkpoint tiles show `Toll` plus the current toll amount; built tax office
tiles show `Tax` plus the current 4% tax amount calculated from the active turn
player's net worth, so the displayed amount changes as turn ownership advances.
Suit and change-of-suit tiles render clean inline SVG suit icons for spade,
heart, diamond, and club instead of text labels. The selected web visual
direction uses a white tile border for these suit tiles, white suit-name text at
the top, and suit-colored icon fills only: heart is pink, diamond is yellow,
club is green, and spade is blue. The normal suit tile shows one large suit
icon. The change-of-suit tile shows the same large current suit icon plus a
small unhighlighted row of all four suits below it. The club icon uses the
selected smooth custom silhouette based on the "29D Slimmer Width" mockup.

The selected bank-square visual direction is candidate 01 "Classic": a bold,
single-color classical bank silhouette with a triangular pediment, four simple
columns, and a two-step base. It should use the same clean filled-vector language
as the suit icons. The implemented bank tile uses a white border and `BANK`
label above this gold silhouette on the standard dark tile background. The
stockbroker should read as an architectural sibling to
the bank, using a brokerage or exchange building in the same bold one-color
language, while remaining distinct through its roofline, storefront, ticker,
signage, windows, or market motif. The current review sheet contains twenty architectural
directions: the original ten plus clock-market, twin-tower, candlestick-hall,
rotunda, stepped-exchange, glass-exchange, corner-broker, clearing-house,
market-terminal, and rooftop-ticker variants. All candidates use the full
fitted `STOCKBROKER` label required by the shared SVG tile hierarchy.
A second focused refinement sheet adds five New York Stock Exchange-inspired
directions built around broad pediments, dense columns, flags, and monumental
steps, plus five directions that integrate a bull face into the pediment,
roofline, portal, crest, or frieze. Focused candidate 21 "Grand Portico" is the
selected production direction: a fitted `STOCKBROKER` label above a broad
market-green (`#62d6a1`) six-column neoclassical exchange facade. Its triangular
pediment contains a dark upward market-line cutout, and the facade sits on the
standard dark tile with a white border. The minimap reuses the same label-free
facade. All other candidates remain review-only explorations.

The venture square uses a white border and a fitted white `VENTURE` label at the
top, matching the label hierarchy of the other SVG-based special squares. Below
the label it shows the selected thicker B3 question-mark silhouette in heart
pink on the standard dark tile. The full mark, including its clearly separated
circular dot, is centered in the space below the label with comfortable inset
from the tile border and no secondary imagery.

The boon square uses selected candidate 01 "Classic": one mathematically regular
five-point star below a fitted `BOON` label on the standard dark tile with a white
border. Its alternating vertices advance in exact 36-degree increments, and its
pentagram-derived inner radius produces exact 36-degree outer tip angles. Its warm
amber-gold is deliberately distinct from the lighter diamond suit yellow. The
boom square uses that same regular amber-gold star in front of an identical
reddish-orange (`#f05a28`) copy rotated 180 degrees behind it, below a fitted
`BOOM` label on the same standard tile treatment.
The take-a-break square uses selected candidate 03 "Full": one pale-yellow,
single-path crescent moon below a fitted `TAKE A BREAK` label in the same
presentation. Neither tile includes secondary imagery.

The roll-on square uses selected candidate 01 "Mono": a fitted `ROLL ON` label
above one clean die seen from a corner. Its silhouette is a true isometric cube:
three equal projected rhombus faces forming a hexagon, with one, two, and three
pips on the top, left, and right faces respectively. Pip centers use the same
affine projection as their containing face rather than hand-tuned screen
coordinates. The top face is off-white and the side faces are two neutral greys,
with dark pips and edges on the standard dark tile with a white border.

The cannon square uses selected candidate 01 "Classic": a fitted `CANNON` label
above one simple cannon reduced to a green barrel, grey muzzle and carriage, and
two yellow wheels with dark hubs. It uses the standard dark tile with a white
border and no secondary imagery.

The arcade square uses selected candidate 03 "Confetti": a fitted `ARCADE`
label above exactly three dotted fireworks that differ in color and visible
size. The large firework is sky blue, the medium firework is pink, and the small
firework is amber yellow, all on the standard dark tile with a white border.

The backstreet square uses refinement candidate 02 "Thick Stroke": a fitted
`BACKSTREET` label above eight clearly separated, thick curved arms with rounded
ends and an open center, closer to a bent firework or whirlpool than filled
pinwheel wedges. The icon is centered below the label at a reduced scale with a
comfortable inset from the bottom border. The tile uses the standard dark
background and white border.
Its icon color defaults unconditionally to sky blue (`#56cfff`); district,
ownership, and destination do not change that fallback. A board may explicitly
override an individual square with a six-digit hex string in
`custom_vars.backstreet_color`, allowing differently colored backstreets to
coexist on the same board.

The doorway square uses a fitted `DOORWAY` label above a closed white pointed
arch: two curved sides rise to a central point, and a straight bottom edge closes
the frame. Three miniature selected Backstreet swirls sit fully inside the arch
in a one-over-two pyramid. All three always share one color: sky blue (`#56cfff`)
by default, with an optional per-square six-digit hex override in
`custom_vars.doorway_color`. The arch itself remains white regardless of that
setting.

The switch square uses selected refinement candidate 03 "Fine": a fitted
`SWITCH` label above one flat circular button. The button has a medium-grey outer
rim, a thin black separator, and a solid yellow face, matching the candidate's
3.5-pixel separator proportion. It uses the standard black special-tile
background and white border with no secondary imagery. The minimap reuses the
same label-free button shape.

The suit-yourself square uses selected candidate 06 "Offset": a fitted
`SUIT YOURSELF` label above a slightly counterclockwise-rotated rectangular
wild card. A white backing holds four colored suit panels in a two-by-two grid;
the panels shift subtly outward from their shared center. The arrangement is
spade blue and heart pink above diamond yellow and club green, with white suit
marks carrying the standard dark outline. It uses the standard black special-
tile background and white border. The minimap reuses the same label-free card.

The board viewport must not resize in response to prompt/sidebar content during
normal play. The board panel owns a stable responsive height and does not stretch
to match the side column, so WASD input, prompt transitions, square details, and
future movement animation do not create apparent board zoom or layout jitter.
After a prompt response is submitted, the client keeps the current prompt mounted
in a short resolving state until the backend sends the next prompt or error.
This avoids transient idle-panel swaps and browser scroll anchoring adjustments
that would make the board appear to flicker vertically during keyboard input.

The board camera has follow and free modes. Follow mode is the default: it frames
six board-square widths across the camera and keeps the active turn player's
current square at the center of the view as that player moves or turn ownership
changes. Deriving this framing from the fixed square width instead of the full
board bounds keeps tile scale consistent across differently sized boards.
Follow mode allows immediate mouse-wheel and minus/plus zoom from 50% to 300%,
but always zooms around the automatic follow target and never permits manual
panning. Its reset control restores the standard six-square framing. Free mode
begins from the current followed framing and enables cursor-centered mouse-wheel
zoom, primary-button drag panning, and the same compact minus, reset, plus, and
follow controls. Reset returns free mode to the original fitted board; Follow
returns to the active-player target while retaining the last Follow zoom.

Automatic Follow-camera changes default to a 360-millisecond cubic ease-in-out
curve. Turn changes, returning from Free Cam, and other automatic reframing use
that default. A same-player move between two squares connected by a board
waypoint overrides it with a fast linear transition for both the camera and
player token. Locally controlled movement uses 100 milliseconds; AI movement in
the default single-human web game uses 135 milliseconds, 35% longer than the
earlier shared timing. This keeps ordinary step-by-step movement direct while
reserving eased motion for broader framing changes. The initial board framing
is immediate. If another follow target arrives during an animation, the camera
retargets from its current interpolated position; entering Free Cam cancels the
animation and leaves the camera at that position for manual control.

Player tokens render in a stable SVG overlay above the square layer so movement
does not recreate the token at each destination. The active turn player's token
is centered on its square at a prominent 0.95 board-unit radius for easier
visual tracking, while inactive tokens retain the compact lower-corner
arrangement. Position and size
changes use the same context-sensitive timing and curve as the Follow camera,
including clean retargeting from an in-progress frame.

Wheel events update the SVG viewBox directly instead of rerendering the React
square tree or applying a CSS transform; this keeps trackpad response immediate
and preserves vector-sharp tiles and text at high zoom. Camera movement applies
only to the SVG board layer: the die in the upper-left and camera controls in the
lower-right keep fixed screen positions and sizes at every pan and zoom level. A
short drag threshold distinguishes free-camera panning from selecting a square.

Board-square decisions use one shared direct-manipulation workflow instead of
lists of square IDs. When a prompt asks the player to choose a square, Follow
camera temporarily becomes Free Cam so the player can pan and zoom. If only a
subset is legal, one static translucent scrim covers the board with clear
cutouts around legal squares. Legal squares therefore retain their completely
normal appearance while the rest of the board recedes as one readable layer.
The scrim is omitted when every square is legal and avoids per-square animation
or filter costs.
One click selects and inspects a legal square; a true double-click confirms it
immediately, and Enter provides the keyboard equivalent. If the workflow began
in Follow, the camera returns to Follow when the decision resolves; a player who
was already using Free Cam remains in Free Cam.

Free-camera pointer capture begins only after movement crosses the board's drag
threshold. A stationary press therefore remains targeted at the underlying SVG
square and can produce native click and double-click events; crossing the
threshold instead captures the pointer for uninterrupted panning and suppresses
the resulting click. This applies equally to ordinary Free Cam and temporary
square-selection Free Cam.

Investment is the first complete consumer of this shared square-selection mode.
Only the active player's owned shops with positive remaining capital remain
inside clear cutouts. Once the shop is confirmed, a compact upper-right widget
asks for the amount and shows current-to-resulting shop value, ready cash, and
the legal maximum. The
maximum is the lesser of remaining capital and cash plus liquidatable stock,
matching the authoritative engine rule. The player may return to square
selection or cancel before submitting. Unrestricted venture/script square
choices use the same interaction with every square legal, while voluntary shop
auctions cut out only the player's auctionable shops and allow canceling.

Voluntary Buy Shop negotiation uses the same direct board workflow. Properties
owned by a non-bankrupt opponent remain clear, while the buyer's properties,
unowned squares, stale ownership rows, and bankrupt players' holdings are not
selectable. Confirming a property opens an offer form with its owner, current
value, district, the buyer's ready cash, and the projected cash difference; the
client submits the canonical `[owner_id, square_id, positive_price]` response and
does not impose a client-only affordability ceiling. The responding player then
receives a contextual deal summary with explicit Accept, Counter, and Reject
controls. Counter prompts retain the originating offer in their server payload,
so browser reload/reconnect can reconstruct the same property, participants,
and terms instead of falling back to a context-free amount field. The backend
remains authoritative for ownership, price, transfer, and liquidation rules.

Voluntary Sell Shop negotiation mirrors the Buy flow in reverse. The seller
first chooses one of the prompt-authorized properties through temporary Free
Cam, then chooses any eligible non-bankrupt buyer and sets a positive asking
price. The review form shows the property's current value and the buyer's
projected ready cash without imposing a client-only affordability ceiling. It
submits the canonical `[buyer_id, square_id, asking_price]` response, after
which the buyer uses the same contextual Accept, Counter, and Reject flow. The
server remains authoritative for live ownership, price, transfer, and any
resulting liquidation.

The Trade action uses a four-step Shop Exchange builder rather than raw JSON.
The initiator first chooses a non-bankrupt opponent with exchangeable property,
then selects one or two of their own properties and one or two of that player's
properties through the same temporary Free Cam board picker. Included properties
remain outlined while the player inspects or toggles another square. The review
step shows both sides of the exchange and lets the initiator choose no gold, add
gold, or request gold; positive protocol values mean the initiator gives gold,
while negative values mean the other player gives gold. The browser submits the
canonical trade object with `target_player_id`, `offer_shops`, `request_shops`,
and signed `gold_offer`. The recipient reuses the contextual Accept, Counter,
and Reject flow; exchange summaries show both property lists, their current
values, and the gold direction, while a counter may modify only the gold term as
defined by the gameplay rules. Ownership and settlement validation remain
backend authoritative.

The game board presents authoritative rolls as a reusable physical 3D die. A
new movement roll tumbles in the center of the board, reveals the backend result,
then travels to its upper-left movement position. There its face displays the
remaining move count, counts down without replaying the animation as movement is
resolved, and becomes blank at zero, while the label preserves the original roll
for the duration of the turn. A non-movement roll requested by an event uses the
same center tumble and authoritative reveal, holds the result briefly, and then
fades away instead of occupying the movement position. Reduced-motion clients
keep the reveal and placement semantics without the cube tumble or travel.

The backend `dice` message identifies whether a roll is for `movement` or an
`event` and whether that message starts a new animation. Remaining-move updates
are static. The server retains only the latest movement dice update for the
active game and includes it without animation when replaying a state snapshot
and pending prompt to a reconnecting browser, so a reload during movement
restores both the original roll and remaining count without replaying the roll.

`CHOOSE_VENTURE_CELL` opens a shared 8x8 Venture Grid overlay. It initializes on
the first unclaimed square and supports
bounded WASD/arrow navigation with Space/Enter confirmation, matching the TUI.
Clicking any square moves the cursor there without claiming it; double-clicking
an unclaimed square claims it immediately. A dedicated claim button provides the
same explicit confirmation path for pointer and touch users. Claimed squares
retain dedicated player colors, and selecting an open square previews any exact
cumulative line bonus that the backend's four-axis line rules would award. The
ordinary action panel is hidden behind the modal overlay, and the browser submits
only the selected `[row, column]`; claim validation and rewards remain backend
owned.

Double-click claiming uses the browser's native time-bounded double-click event;
the client does not remember two same-cell clicks across an arbitrary delay.
After WASD/arrow navigation begins, stale focus and stationary pointer hover are
cleared so only the current keyboard cursor remains highlighted. Pointer hover
feedback returns only after the mouse physically moves again.

`BUY_STOCK` and `SELL_STOCK` prompts open one shared full-screen Stock Exchange
overlay. A `LIQUIDATION` prompt first presents a dedicated asset-type choice.
Choosing stock opens the same Stock Exchange in forced-sale mode; choosing shop
temporarily enters the shared free-camera square picker, where only the
prompt-provided sellable shops remain clear and double-click confirms the sale.
Shops are never sold from inside the stock table. If the player still has
negative ready cash after a sale, the next authoritative liquidation prompt
returns to the stock-or-shop choice before another asset can be sold.

The Stock Exchange's primary table keeps districts in
stable rows with current price, one holdings column per player, and aggregate
district shop value. Rows that are unavailable for the current transaction stay
visible for context but cannot produce a transaction. Selecting any row reveals
all shops in that district in a lower strip with owner color, current value,
current rent, and remaining capital capacity.

The transaction sidebar provides minus/plus, direct numeric entry, and Max
controls; it previews total cost or proceeds and resulting ready cash before
submission. The stock-price row also shows current → projected end-of-turn
price whenever existing pending fluctuation plus the proposed purchase or sale
would change it. This projection accumulates earlier qualifying buys/sales in
the same turn and applies the same ten-share threshold/delta rule as the engine.
Buy and voluntary-sell modes allow cancellation, while liquidation reports the
remaining deficit and offers a local Back control to return to the asset choice.
Shop-picker sales submit the canonical `["shop", square_id, 0]` response;
liquidation stock transactions submit
`["stock", district_id, quantity]`. Ordinary buy/sell submissions retain their
canonical `[district_id, quantity]` shape. W/S or vertical arrows change the
district, A/D or horizontal arrows adjust quantity, Enter confirms, and Escape
cancels optional transactions or returns from liquidation stock mode. All legal
constraints remain sourced from the active server prompt, while display-only
market and shop context is derived from authoritative `state_sync` data.

Stock typography is intentionally larger than the compact board HUD: table
headers, row values, shop metrics, transaction math, and keyboard hints remain
readable at a 1280×720 viewport without increasing the overlay shell, fixed
sidebar width, district row height, or shop-card column footprint. Stock
surfaces use flat translucent fills rather than gradients; buy/sell mode is
communicated with solid header borders and button accents.
At that viewport, stock table headers use 13px text and district labels and
values use 16px text. Shop labels and metric names use 13px text, while shop
owners and metric values use 15px text. Transaction labels and values use at
least 14px and 16px text respectively (the primary stock-price value is 18px),
and keyboard hints use 13px text.

When district navigation switches from pointer input to W/S or arrow keys, the
previously clicked row is blurred and stationary pointer hover is suppressed so
only the current keyboard district has a visual selection indicator. Pointer
hover feedback resumes after the mouse physically moves again.

After a successful claim, the backend draws the card and pauses on a
`venture_card_revealed` presentation barrier before executing its script. The
browser queues the presentation and shows its name and description in a centered
modal with no automatic timeout. Only the drawing player's assigned client can
acknowledge it using click, Enter, Space, or the explicit continue control;
observers see `Waiting for Player …`. The card script and any decision it
produces begin only after the server validates the owner's acknowledgment.

Blocking presentations are stored in a FIFO client queue rather than a single
replaceable notification slot. Ordinary board controls and prompt keyboard
handling are suppressed while the queue is non-empty. A submitted acknowledgment
is sent at most once, and the active presentation remains mounted in a resolving
state until the server broadcasts `presentation_resolved`. Reconnecting clients
receive the pending presentation again with its original request ID.

For local default-server play, a browser disconnect or reload should not require
restarting the Python server. The backend treats human slots as active socket
bindings rather than historical assignments, and the local web client explicitly
force-claims Player 0 in the default game when it connects. This lets the
visible browser take over from a stale-but-still-open local socket during
development. After a claim, the server immediately resends the authoritative
game state, any active input prompt, and any active presentation barrier.

The displaced browser must not keep presenting a board it can no longer
control. On replacement close code `4001`, it clears the current game state,
prompt, pending-response lock, dice, and presentation queue; returns to the
join screen; and displays the server's replacement reason. An
`input_rejected` message always releases the pending-response lock. If that
message reports ownership loss, the client performs the same disconnected-state
cleanup; otherwise it remains connected while the server replays the current
snapshot and prompt.

## In-Game Development Reports

Connected development games expose a fixed corner control for reporting a bug,
minor fix, or suggestion without leaving the match. The control uses a custom
bug-in-a-speech-bubble SVG and an explicit accessible name. It is absent from
the connection screen and opens a modal above all gameplay presentation. While
the modal is open, prompt and presentation hotkeys are suppressed so typing a
report cannot accidentally move, buy, confirm, or dismiss a game interaction.

Every report requires a short summary and description and includes category and
urgency. Capturing the authoritative current game state is optional and off by
default. A single PNG, JPEG, or WebP image up to 10 MiB can be dragged into the
form or selected through the file picker; the client previews it and supports
removal before submission. Images travel as a validated MIME type, original
filename, and Base64 body. Validated repair batches and live runtime deployment
are separate operations, so submitting feedback cannot request an
interruption.

The client sends `submit_report` with the report fields plus its current game
and player identifiers. It keeps the complete form draft mounted while the
server processes the request and after any failure. A `report_result` failure is
shown inline with a retry path; success replaces the form with the newly created
Beads issue ID. Beads remains the only issue tracker—the browser does not create
or manage a second status system.

The report modal uses its own comfortably readable typography rather than the
compact board HUD scale. Labels, fields, controls, helper text, errors, and the
success state remain legible at the supported 1280×720 viewport, with overflow
contained inside the modal instead of enlarging unrelated game UI.

## Royal Atlas

The [Royal Atlas](atlas.md) at `/atlas` displays the 24 Blender settings and 48 miniatures, including at 58° on the courtyard tiles. The optional `/trodain?realm=<slug>` selects one environment and score for a regular match. The plain courtyard route remains the default. The client resolves special squares from the current game state. The gallery’s proposed pieces and demonstration layouts never change server rules.

## Shop model studies

The [Orchard Market comparison](../artifacts/shop_studies/comparison.png)
shows five art directions for a Level 1 walk-up stand and a Level 3 shop
worth roughly $500. The levels and amount are visual references only. The
default client uses SVG tiles. Both board views use authoritative shop values.

Each [Blender 4.5 scene](../artifacts/shop_studies/) contains two editable
mesh collections suffixed `-L1` and `-L3`. Move a collection's parent empty
to position the whole shop. Its local origin marks the tile center at ground
level, with Z up and the storefront facing negative Y. Both levels fit within
the same four-unit square. The studio collection holds the orthographic camera,
ground and lights separately. Use F12 for the full Cycles materials and neon
compositing. The PNG beside each scene shows that view.

### Seven-level ink and wash set

The [gray lineup](../artifacts/star_shops/01-gray.png) develops the selected
ink and wash direction for small board pieces. Levels 1–5 progress from an open
stand to a domed emporium. Bonus levels 6 and 7 are a linked plaza and a
resort tower. The slim slate sign carries one small five-point star per
level. The windows and glazed doors use unlit blue-gray glass.
The stall uses plain canvas. Levels 2–4 have smaller panes, with a short
awning at Level 2 and arched displays at Levels 3 and 4. The plaza towers
and the resort lobby extend to the ground. [Both entrances](../artifacts/star_shops/board/trodain-lobbies.png) have static
revolving doors with curved surrounds, angled glass and brass posts.
The original Wii progression informed the relative scale. All geometry
and materials are original to this project.

The [Blender file](../artifacts/star_shops/star-shops.blend) has five scenes.
`01-gray` contains levels 1–6 and the selected [Level 7 Sunburst](../artifacts/star_shops/05-sunburst.png).
`02-colors` uses linked copies
for [four example owner colors](../artifacts/star_shops/02-colors.png).
In Material Preview or Rendered view, change **Object Properties → Viewport
Display → Color** on any shop. The shared Owner shader reads this property
per object, leaving the stars, ink, trim and windows unchanged. Use Alt+D
for another linked copy.

The [GLB exports](../artifacts/star_shops/glb/) each contain one mesh with
two material slots and a ground-centered origin. The seven selected models
range from 374 to 1,636 triangles. Set the base color of `Owner` per instance and keep
the vertex colors on `Fixed`. The GLBs retain the modeled outlines. The
procedural paper grain is specific to the Blender materials.

`03-board` and `03-board-low` share the same 32 shops, four-unit tiles,
uniform shop scale of 0.83 and orthographic framing. The [54° view](../artifacts/star_shops/03-board.png)
shows all star signs. In the [31° view](../artifacts/star_shops/03-board-low.png)
other buildings obscure stars on two Level 3 shops. Angles are measured
above the board plane. These test scenes do not set engine price thresholds,
change the live board, or assign new player colors.

`04-crowns` keeps the [three Art Deco resorts](../artifacts/star_shops/04-crowns.png)
in blue at the same scale. The selected [7A Sunburst](../artifacts/star_shops/glb/level-7a.glb)
uses the shop's owner color on its roof, fluted crown and spire, with
limestone ribs. The side terraces are bare. Two palms flank the lobby.
7B Ocean Liner and 7C Twin Peaks remain comparison models only.

### Trodain 3D price study

The [Blender board](../artifacts/star_shops/board/trodain.blend) keeps all
29 Trodain tiles at their original four-unit grid positions on one level.
The [seven-level comparison](../artifacts/star_shops/board/trodain-levels.png)
uses linked copies of the same meshes at their actual board scales.
The [portable GLB](../artifacts/star_shops/board/trodain.glb) includes the
board, shop meshes, owner colors and flat digits. The felt backdrop,
procedural wash and studio lighting stay in Blender.

Each square measures 3.974 units on each side. Its perimeter rises 0.052
units above the playing surface. Each storefront runs parallel to the
tile edge. Center the horizontal bounds of the whole shop mesh, including
awnings and steps, on the 3.718 × 2.606 shop area. The 1.112-unit price
strip sits flush with the shop area at the front. The flat digits sit
0.0015 units above the strip. All cameras share these placements.
The seven uniform scale factors are 0.82, 0.76, 0.694, 0.683, 0.682, 0.645
and 0.715 in level order. Width, depth and height increase with each tier.
The plaza measures 2.29 units wide by 3.84 high. The resort measures
2.79 wide by 6.22 high.

The [height study](../artifacts/star_shops/board/shorter-towers.blend)
compares [three pairs](../artifacts/star_shops/board/three-heights.png)
from left to right at 100%, 85% and 72.25% of original height.
The `-short` and `-low` GLBs preserve the footprint and the first 1.75
model units of the facade, including the stars and revolving doors.
The [85% lineup](../artifacts/star_shops/board/shorter-lineup.png) shows
how the middle pair compares with Levels 1–5. The lowest plaza is
2.77 units tall, slightly below the 2.87-unit Level 5 emporium.
The Blender board retains the original pair for comparison. The playable
courtyard uses the middle pair.

The Wii reference for owned shops places the price digits in a flat strip
near the front of the square. With the original ten-unit pitch converted
to four units, its five digit planes span 0.60 to 1.59 units forward of
center. The reference uses a raised sale sign for unowned shops. This
study keeps the gray shop's purchase price on the same strip as rents.

The two bank-centered perspective views use the project's US Wii planar
camera measurements from the local game camera manifest. Both use a 35°
vertical field of view. At four units per tile, the [36° dice camera](../artifacts/star_shops/board/trodain-dice.png)
has a radius of 26.8 and an image-up offset of 4.2. The
[58° follow camera](../artifacts/star_shops/board/trodain-follow.png) uses
32.8 and −0.16. These are local views. The camera data alone cannot
establish how the original renderer handles every possible overlap.

For the full-board study, the [31° front](../artifacts/star_shops/board/trodain-front-31.png)
and [31° angled](../artifacts/star_shops/board/trodain-31.png) views allow
buildings to cover prices behind them. In the front view the last
obstruction was the resort in front of 4,560 at 79°. The first whole
degree that cleared every digit was 80°. Both the
[front overview](../artifacts/star_shops/board/trodain-front-82.png) and
[angled overview](../artifacts/star_shops/board/trodain-82.png) use 82°
above horizontal to leave a margin. This angle is specific to our model
study. Close-ups show the [bank head-on](../artifacts/star_shops/board/trodain-front-bank.png),
[bank from the side](../artifacts/star_shops/board/trodain-bank.png) and
[resort corner](../artifacts/star_shops/board/trodain-close.png).

The [amounts](../artifacts/star_shops/board/prices.csv) come from
`boards/conversion_tests/trodain/trodain.json` with four basic AI players,
random seed 205, after 112 turn advances. The 19 owned shops show
`current_rent`. The gray stand shows its purchase price of 210. For this
study, levels advance at rents of 50, 100, 300, 1,000, 3,000 and 5,000,
using base rent for the unowned shop. The courtyard uses the same rent
thresholds to select models. This visual mapping has no effect on game rules.

### Bank and suit model study

The [five-piece lineup](../artifacts/star_shops/landmarks/Five-pieces.png)
uses the shop set's ink contours and painted surfaces. The
[bank](../artifacts/star_shops/landmarks/Portico.png) keeps the four columns,
triangular pediment and two steps from the bank icon. A raised gold dollar
sign marks the entrance. A ribbed gold dome identifies the bank from above. The
glass is unlit. The [four suits](../artifacts/star_shops/landmarks/Four-suits.png)
stand upright on round feet. Each has a brass rim and two matching
beveled faces, 0.996 units apart.

In the Blender `Rotation` scene, each suit turns around its own vertical
axis while its tile and name stay fixed. The [game speed](../artifacts/star_shops/landmarks/Game-speed.gif)
is one turn every eight seconds. Blender uses linear keys at frames 1
and 161 at 20 fps, with playback ending on frame 160. Each suit GLB
contains an eight-second rotation clip around local Y. The courtyard
rotates the model pivot at the same speed. The original
[GIF](../artifacts/star_shops/landmarks/Rotation.gif) and
[MP4](../artifacts/star_shops/landmarks/Rotation.mp4) show the earlier
four-second preview at twice game speed.

The [Blender study](../artifacts/star_shops/landmarks/landmarks.blend)
contains linked examples on the same flat four-unit Trodain grid. Each
piece has a ground-centered origin and faces negative Y. Its center sits
0.385 units behind the tile center. For these five preview tiles, the name
sits on the front edge so the model leaves it visible. Compare the
[58° board](../artifacts/star_shops/landmarks/Trodain-58.png) with the
[82° overview](../artifacts/star_shops/landmarks/Trodain-82.png). The
shop transforms and prices match the previous study.

The [five individual GLBs](../artifacts/star_shops/landmarks/glb/) each
contain one mesh and one material, excluding the labeled board tile.
Keep both the vertex colors and the embedded wash texture when importing.
The bank uses 3,054 triangles after removing coincident roof trim. The
suits range from 640 to 2,422.

### Playable Castle Trodain courtyard

Run `venv/bin/python scripts/play_trodain.py` from the repository root and
open [Castle Trodain](http://127.0.0.1:5187/trodain). The first view is a
read-only preview from a seeded match. **Play match** connects to the local
WebSocket server at `ws://127.0.0.1:8877` for a new game with one human and
three AI players. The server controls turns, rolls, legal moves and prices.
Ctrl+C stops both services and the AI processes.
Set `RTR_TRODAIN_WEB_PORT` and `RTR_TRODAIN_SERVER_PORT` to distinct
unused ports to run a separate preview alongside an existing match.

**Tab** cycles courtyard speed through **1× → 1.5× → 2× → 1×**. The
speed indicator also works as a button. A held key advances only once.
The speed selected in preview carries into the match and is sent again
on reconnect. Text editing, report forms and modified shortcuts keep their
keyboard behavior. A page reload starts at 1×.

The courtyard clock tracks game time continuously across speed changes
and reschedules the remaining time on active waits. Scene motion, dice,
the arcade, shop tours and HUD counters use that clock. CSS animations
and transitions use the same playback rate. Keyboard timing, sound and
music stay on real time. Player choices still wait for input at every speed.

**Play match** starts *Pennants in the Sun*, an original, soft orchestral
piece in 6/8 at 66⅔ dotted quarters per minute. The recording combines
local GarageBand instruments with custom plucked strings and percussion.
The [editable MIDI score](../artifacts/trodain/music/Pennants.mid) has a
four-bar introduction (7.2 seconds) that plays once, followed by a repeating
56-bar theme (100.8 seconds). The 44,100 Hz stereo recording at
`/trodain/pennants.flac` repeats the theme’s first four bars at the end
so Web Audio can loop over `[14.4, 115.2)` seconds. An extra 100 ms
beyond the loop end gives browser resamplers the next notes to read
instead of silence. The shared mute control lets the music continue
silently. It fades into the victory cue and stops on exit. Only the
[listening preview](../artifacts/trodain/music/Pennants.m4a) fades
out at the end of the recording.

During local play the stock exchange uses the player's extracted
`13_BGM_STOCK` recording for purchases, sales and sales during liquidation.
The local Vite server serves it from the ignored `web/.runtime/stock.wav`.
It stays out of Git and the production build. The stereo 32 kHz WAV
contains 291,092 original frames followed by 3,200 frames copied from
the loop start for resampling. Playback begins at zero and repeats
frames 14,336 through 291,091. The courtyard music resumes when the
exchange closes. If the recording is unavailable, the courtyard music
continues throughout the trade.

React reuses the game client and App widgets for decisions and events.
Three.js draws the [castle, gardens and pieces](../artifacts/trodain/) from
Blender meshes. The shader anchors paper grain to each model so the wash
moves with it. Shops use owner colors and the 85% versions of Levels 6 and 7.
The bank, arcade, characters and upright suits are 3D. Boon, Take a Break and
Venture use flat painted icons. Each suit turns once every eight seconds
unless reduced motion is enabled. The five palace flags and both fountains
animate their mesh vertices under the same preference. The four-unit grid
floats 12.8 units above the courtyard (3.2 tile widths) and shifts 2.5 units toward the viewer
along +Z. Each tile is a solid, beveled slab with a slightly raised rim.
Shops and price strips share one horizontal face. A tile spans 3.986 units
on a four-unit pitch. The rim is 0.33 units wide, with a 0.368-unit outer
corner radius and a 0.038-unit inner radius. Its eight contour rings share
one geometry per tile. Overview shifts the characters off the price strips.
The Arcade faces the front of the board. Price changes reuse the shop mesh
and repaint the existing tile texture. The renderer follows the display
refresh rate, interpolates shop offsets using elapsed time, limits updates
to the moving ranges of the fountain and flag meshes, and reuses the
shadow map between changes.

The [four miniatures](../artifacts/trodain/characters.png) are a blue dragon,
red king, yellow princess and green knight in seat order. The
[portraits](../web/src/trodain/Portrait.tsx) match their silhouettes. The
[Blender generator](../artifacts/trodain/characters.py) builds an
[editable master](../artifacts/trodain/characters.blend) and four GLBs with
2,400 to 3,616 triangles each. One material carries the painted colors and
the other takes the player's color. The bank stays horizontally centered at
74% scale, 0.6 units behind tile center. Up to four characters share a row
in front of the steps without moving the building when turns change.

#### Screens and review

The [screen registry](../web/src/trodain/screens.ts) assigns each of the 22
input types to a renderer. The upper-left menu handles turn actions, shop
purchases, investments and stocks. A locator at lower left and the player
tray at lower right leave the center clear for movement. The overview
temporarily hides both in a live game. Narrow windows stack the roster
along the bottom. The venture grid, card reveal, promotions, payments,
market changes and final standings use illustrated courtyard panels.
The local promotion shows the level change first, then itemizes the salary
and resulting cash balance. During AI playback the same two promotion
pages advance automatically on the game clock. Collecting a suit updates
the tray immediately.

The intended player-facing label for a square is its name. IDs belong in
the engine and protocol. The current prototype still displays numbers
pending the board naming pass tracked in `road_to_riches-eo09`.

WASD moves through menus and board choices. Space confirms and Escape
backs out where allowed. Clicks remain available. The bank first offers
to buy stocks with the full roster and locator still visible. Yes opens
the exchange and starts its music. Back from the district list returns
to the offer. No declines the request. Buying, selling and forced sales
share a two-stage exchange. The first view groups a
district map, prices, all four holdings, funds and shop details. W/S
selects a district. Space opens the quantity and cash projection. Each
purchase starts at the largest affordable quantity, up to 99 shares.
A voluntary sale starts at one share. A forced sale starts at the number
needed to cover the deficit, limited to the shares held in that district.
A/D adjusts shares, W sets the maximum and S sets the minimum. Space submits.
The order shows the execution price, projected cash and projected price
even when the quote is unchanged. The price projection includes earlier
pending trades. A filled order gets its own receipt before any settlement.
The active player's Space or click releases it. AI trades advance automatically.

Investing starts with a yes/no offer, then a board picker with a shop card
and district holdings. WASD navigates eligible shops spatially and Q/E cycles
through them. Space opens the largest amount allowed by remaining capital and
the server's spendable balance. A/D picks a digit, W/S changes it, and Space
submits. Escape returns one step. The comparison shows shop value, rent,
remaining capital and the immediate district quote. A warning identifies the
amount that would require selling stock. The camera moves to the improved
shop for two timed messages, then a separate market change if applicable.

The [stock drop at 41:39](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=2499s)
in the Castle Trodain footage pairs a blue arrow with red figures. The
[rise at 44:09](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=2649s) pairs
an orange arrow with green figures. In this courtyard, both the arrow
and the figures use green for a rise and red for a fall.

As the camera centers on the district, gold glints and illustrated share
certificates sweep across the lit board. The prices appear above the four
portraits, which show each player's shares and signed gain or loss from the
server. The cards settle by 420 ms, within the existing AI presentation.
The player can continue immediately. Reduced motion skips the sweep and
displays the cards with a stationary arrow. An unchanged price has neither
the sweep nor an arrow.
Following the [stock move at 44:06–44:09](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=2646s),
the camera fits all shops in the affected district below the market
header. The HUD remains visible. When the presentation closes, the
camera resumes tracking the player.

The purchase prompt and each subsequent shop visit replace the four-player
roster with the buyer’s portrait, stock value, ready cash and net worth in
the lower right. The panel follows the buyer named in the presentation.
For a first shop the purchase display advances automatically after 850 ms.
For district growth a centered banner announces the buyer’s second, third
or fourth shop in the district. The camera visits the affected holdings
before returning to the purchase. The two lines at the top show the rent
and max capital changes. Press Space on the banner and after each glow.
AI tours advance automatically after a 1.65-second banner and 2.55 seconds
per shop.

The shared transaction controls handle auctions, offers, counteroffers,
trades and liquidation. They receive selections from the same 3D board.
The [commerce views](../web/src/trodain/Commerce.tsx) show the lot,
participants, balances and terms using existing client state. Purchase
and investment cards share the same district strip on desktop. Movement
keeps its current step count while bank questions and blocking receipts
temporarily hide the die.
Rent receipts include commissions and dividends supplied by the server.
Nonblocking notices translate known log messages such as Boon, shop
closures and sales. Results stay on screen after the server closes.
**Back to courtyard** returns to the preview.

The development [screen gallery](http://127.0.0.1:5187/trodain-review.html)
runs 68 examples through the same client components in a single embedded preview. Select an
example or use the arrows. Alt+G returns focus to the selector. Submitting
advances to another example without connecting to a match. The fixtures
include choices found on other boards, including cannon destinations
and vacant plots. The Arcade intro and three reel outcomes are previews.
The current server gives no prize on the Arcade tile. The gallery stays
out of the production build.

Use `/trodain-review.html?audit` to test the examples and 31 additional
interaction states at six viewport sizes in one reused preview. At 880 × 495
the inspector measures each typeset line separately from its enclosing
control. It checks key panel bounds, font sizes and text positions against
[reference coordinates](../web/src/trodain/referenceGeometry.ts). The
[courtyard comparison](trodain_parity.md) records the video timestamps,
window and text measurements, checks and differences from the Wii footage.

#### Shop price reveals

The [reference purchase sequence at 11:27–11:39](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=687s)
informs the courtyard camera and timing. The view starts on the purchase
with the previous rents visible. It visits the buyer’s existing shops
first, returning to the new shop last. Each 500 ms move centers a tile
at 58° from horizontal. The view rises to 77° if a tall shop immediately
south would hide the price. At arrival, the new rent and building level
appear together with an 850 ms gold flash and rising stars. Reduced motion
uses a stationary highlight and direct cuts between shops.

The tour changes only the rendering. The live state already contains the
purchase. The tile labels use the server’s quoted amounts, including
temporary modifiers. Earlier building levels come from the prior district
ownership count. When the presentation ends the tiles render directly
from the current board again.

#### Courtyard die

On a human turn, pressing Space on **Roll dice** lifts the die above the
active character. It glows and spins faster until the player presses Space
again to release it. Enter and the corresponding on-screen buttons work as well.
Only the release sends the roll command. Holding a key cannot trigger the
second press. A change of prompt or turn cancels the charge.

The server determines the result. The client carries the hovering die's
orientation into the throw, changes its spin at impact, and settles on the
reported face after three diminishing bounces. The die then docks as a
remaining-step counter. AI turns and event rolls proceed automatically.
Reduced motion keeps the die still and preserves the two inputs.

#### Camera reference and framing

The US Wii build ST7E01 has 22 planar camera records starting at file offset
`0x44F5E8` in `main.dol`. Its vertical field of view is 35°. The
[camera presets](../web/src/trodain/camera.ts) scale distances and image-up
offsets by 0.4 to match the tile pitch. Elevation is measured from horizontal.

| Row | Reference use | Elevation | Distance | Image-up offset |
| --- | --- | ---: | ---: | ---: |
| 1, 12, 15 | Avatar, stocks or cards, auction | 58° | 32.8 | −0.16 |
| 3 | Tile cursor | 55° | 48 | 2.4 |
| 4 | Map | 75° | 40 | −0.4 |
| 5 | Dice | 36° | 26.8 | 4.2 |
| 7 | Victory | 25° | 26 | 3.76 |
| 11 | Store purchase preset | 40° | 29.6 | 1.2 |

In the 60 fps Dolphin recording from slot 05, the bank view drops for the
die (frames 1313 and 1666). It returns to avatar follow on release. The
Lens Shop stays framed the same way through the stop prompt, ordinary buy
prompt and purchase (8583, 9196 and 9447). The web client reserves the 40°
shot for a forced buyout. An adjacent hop took about eight frames (5412–5420).
The die docked about 34 frames after release and route indicators returned
around frame 52. These are timing estimates from one turn.

Live turns and the opening showcase use a 35° vertical field of view. The
showcase looks down at 48° and fits the near edge of the board, the palace
and the outer bends of the route around the controls. The selection survey
(75°) and **Board overview** (82°) use a custom 3° vertical field of view.
The 82° view keeps prices clear of tall shops. Drag to pan, use the wheel or
zoom buttons to adjust the view, and use **Reset camera** to restore automatic
framing. During travel, use WASD to move. The arrows show the allowed keys,
including two-key diagonals and the reverse direction for undo. Clicking a
tile only inspects it. Enter or Space rolls the die or confirms a stop.
The server still decides every legal destination.

Pointer hover lasts only while the same player, square and camera view
remain in place. Moving with WASD, panning, zooming, resizing or losing
pointer or window focus clears the previous hover. The renderer compares
the camera pose with the pose at the last pointer hit, avoiding a raycast
on every frame. Legal destinations, selected properties and highlighted
districts remain independent of hover.

## Non-Goals for This Pass

* No online hosting or auth.
* No lobby UI.
* No final art assets.
* No gameplay-rule changes.

## Follow-Up Design Work

Before visual polish begins, define:

* board background asset contract
* sprite/token animation layer contract
* complete prompt-specific UI coverage
* lobby/create/join flow
* responsive mobile/tablet layout expectations
