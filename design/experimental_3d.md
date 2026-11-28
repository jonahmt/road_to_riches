# Experimental 3D browser presentation

This presentation is isolated on `codex/3d-experiment`. The user approved trying
the board, board objects, textures, and overall interface theme together, then
reviewing the result in the browser. It is not a change to the gameplay rules or
an adoption of this art direction on the main branch.

The [approved pacing proposal](presentation_pacing_proposal.md) records the
reference-motion review and coordination design. Its implementation is described
below. The pushed tag `codex/pre-pacing` preserves the complete pre-change state
at `7403c7b`, including the approved reference proposal.

The reference is [Fortune Street on Wii](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=2427s),
especially the turn beginning at 40:27. The relevant visual ideas are substantial
board tiles, shop price signs and buildings, bright physical player pieces, an
angled camera following the active player, and warm frames around dark menus.
A detailed 3D environment is outside this experiment's requested scope. The
models and textures here are generated from local geometry and existing project
art; the video is a visual reference.

The approved first playable version is preserved by the pushed annotated tag
`codex/3d-first-pass` at `69aa138`. Detail refinement continues on the same
experimental branch, so the tag remains a stable comparison and recovery point.

## Original Wii graphics import

### Project-original transaction style slice

The `codex/original-shop-ui` slice replaces the reference-only shop transaction
presentation with project-owned artwork while keeping the established board,
camera context, input values, and presentation boundaries. The visual brief stays
close to the readable Fortune Street composition—board visible behind a compact
property deed, strong purchase amount, cash before/after, and an explicit two-choice
decision—but uses bespoke merchant-led illustration, color, type, and emblem details.
It does not copy Nintendo art. The stable style IDs are `merchant` and `midnight`;
the stable project-art IDs are `storefront` and `mark`. Merchant/storefront is the
default. Both style choices use the same actor, camera, authoritative fixture, and
board framing so review comparisons measure the UI rather than different scenes.
The review-facing names are **Merchant Brass** and **Arcade Marquee**. Merchant Brass
uses dark translucent panes, warm brass rules, and restrained merchant-sign details.
Arcade Marquee keeps the same migrated element slots and actions while using cream
ticket surfaces, navy linework, amber accents, and numbered arcade glyphs.
The saved `midnight` ID is retained for compatibility; it no longer describes the
visual direction shown to reviewers.
Both treatments keep the migrated in-game anchors: upper-left purchase question and
decision, upper-right finance/roster/shop facts, lower-right buyer HUD, lower-left
minimap, and a top-centered rent toast. Settlement is the unobstructed normal board
with the acquired 3D shop and ordinary lower-right standings.
Both project treatments also share one humanist typography system based on the locally
available Trebuchet MS stack. Labels use regular strokes and sentence case; financial
amounts use the same family at a sturdier weight with lining tabular figures so four-digit
cash and prices remain aligned. Condensed display faces and all-caps styling are not used
for project menus, purchase/rent overlays, or project HUD values. Reference/native asset
imports retain their own bitmap typography.

The same selected style applies to the local pre-roll action menu, ordinary shop
purchase and settlement, and the rent receipt. Existing server responses remain
unchanged: purchase sends the existing boolean, turn actions send their existing
values, and rent uses the existing owner acknowledgment. The project pack is now
the normal no-environment build; explicit `reference` and `none` builds remain
available. Missing project imagery falls back to the project-owned shop mark and
state-derived text, never to reference assets.

`/review-scene` is an explicit embeddable design-review entry, separate from live
games. It renders the production App and components over one deterministic Trodain
snapshot through a private in-browser transport. Stable stages are `turn-menu`,
`purchase`, `settled`, and `rent`; query parameters and the
`rtr:shop-review-selection` postMessage select the stage/style/art. The review
service persists the selection through `/api/design-review/v1/selection`. Ordinary
games opportunistically read that server-owned selection and safely use defaults
when the review service is absent. Review fixtures never enter a live match.
The comparison wall embeds exactly two live production 3D review scenes by default—one
per style—so both board/shop combinations remain visible without opening extra tabs.
Their board controls permit rotation and zoom around the modeled shop. Four compact
release-QA captures per style keep all completed 3D stages simultaneously visible;
selecting one switches both live scenes to that actual stage. These captures avoid
remapping the layout or creating eight additional WebGL renderers. The earlier flat
board photograph is no longer used.

The `codex/fortune-street-graphics` branch starts from the 3D experiment at
`ed8e1e8`. Its target is a 1:1 recreation of the Wii presentation, including the in-game
HUD and menus, models, textures, shading, animation, camera and effects.
Road to Riches remains the authoritative game server. The web client reads its
existing state and presentation events and sends its existing input responses.
For example, the die shows the roll resolved by the server, and a Wii-styled
turn menu submits the action attached to the current input request. Controls
for project-specific actions retain their existing behavior. The first stage
recovers resources locally from an extracted Fortune Street disc. Keeping the
original BRRES containers intact preserves data a browser exporter might omit,
including skeletal, visibility, material, and camera animation.


### Financial menus on Castle Trodain

The native bank ceremony uses the three stages in `ui_game_028`. The English
promotion banner animates over the board, followed by the old and new levels,
then the salary breakdown. The first confirm reveals the salary. The final
confirm acknowledges the server presentation. The numbers come from the
server, including the comeback bonus when awarded. Rent uses the 505 × 100
payment window from `ui_game_016`. Each dividend recipient has a separate HUD
bubble. It shows the signed amount and points to the rent bubble on the same
row, or to the recipient's HUD row when there is no rent adjustment. Stock changes use the price pair and seat panels from
`ui_game_023_scene` and `ui_game_023a`. The arrow texture from `ui_game_023b/c`
scrolls behind those panels, green on price increases and red on decreases.
A flat change can report a share bonus without displaying a directional arrow.
Reduced motion holds the arrow in place. The board stays fully lit during
stock-price notifications, including a flat-price share bonus. The district
and quantity selection stages dim the board with a black scrim beneath the
active panes. These screens share the original window
corners, transfer arrow, confirm glyph and game font at a common 480-unit
reference height. Asset exports stay in the local ignored directory.

The native shop inspection and investment panels frame the rank's board model
with its neutral or original seat-specific material palette. The rank sprite
remains a fallback when the matching model cannot load. Question-mark Venture
tiles retain their flat marker, while the hovering card is reserved for
Suit Yourself squares.

The district and quantity stages of buying and selling stock use the table and
shop comparisons in `ui_game_018_scene`. The original stock-sale sequence at
41:01–41:07 shows the payee receipt, the liquidation choice with the player's
balance sheet, the per-district holdings and sale preview, and a white sale
confirmation. Investment, forced buyout and liquidation use the gold, eligible
shops and limits from the current server request. Trade terms support the
server's one- or two-shop exchange on each side and signed gold adjustment.
Auctions accept the server's minimum bid and available cash. The browser
keeps the server's turn-based bid sequence. Remote shop offers use the board
picker and show the selected shop, the other player's name, and the proposed
cash change in the existing finance forms. Sellers can compare eligible buyers'
cash, stock value, and net worth before setting a price.

In the recorded Dolphin purchase, frames 9330–9440 show the Lens Shop moving
to the buyer, its card gaining the owner's color, and ready cash counting down
while the asset panels remain on the board. The normal player HUD then returns.
The local client identifies this transfer from both authoritative snapshots.
It renders this transition without an extra receipt or a second buy input.

Run the importer from this worktree with the path to the extracted disc root:

```sh
python3 tools/import_fortune_street_graphics.py "/path/to/VANILLA-FILES"
```

The Trodain scene adapter keeps the seagull GLB's local bind scales on its
child bones when an older animation export repeats its inherited body scale.
The birds retain their routes and wing motion without obscuring the board.

The importer writes a local resource index and decoded files under `.runtime/`.
The source assets and generated graphics stay on the machine that ran it.
For the 18 standard English-language boards, the scene files provide model
placement and animation references. All 440 distinct board/model-name pairs
referenced by those scenes resolve in the corresponding English background
archives. The English board-object archive also holds the square meshes,
upright suit markers, buildings, and die. Character archives include action
clips that the presentation layer will need to select from game events.

The mesh exporter writes three self-contained GLBs from the English board
archive. They contain the upright heart, its floor square, and the first shop.
Each retains source positions, normals, texture coordinates, vertex colors, and
rigid bind transforms. The draw records supply the material bindings. The GLBs
carry the primary texture for use in ordinary glTF viewers.

The model, material, and browser preview commands run from the worktree root
after the import above and the usual web dependency setup:

```sh
python3 tools/export_fortune_street_models.py .runtime/fortune-street-graphics/game/langEN/game_board_EN.brres
python3 tools/fortune_street_materials.py
node web/scripts/build-fortune-street-preview.mjs
```

Open `.runtime/fortune-street-preview.html` to orbit the original models and
compare their Wii material stages with their base textures. The page embeds its
models, shader data, and textures and can be opened offline. The English shared
archive contains 86 models. An inspection passed 58 through the current static
geometry reader. The other 28 require support for additional mesh, material, or
vertex formats. Animated characters require skinning and animation playback.

On this branch the playable 3D board loads the original floor and raised marker
on ordinary heart squares when the two GLBs and material manifest are present at
web build or dev-server startup. Without those local assets it uses the existing
board artwork. The sample shop is available in the offline viewer.

The web shader replays the sampled assets' GX texture-combiner stages with
integer rounding, native texture coordinates, and per-vertex colors. The heart
uses two camera-normal maps and a light-dependent specular map in addition to
its base texture. Its specular direction in the preview comes from the first
light in the Yoshi’s Island scene. The archive records the material state;
which lighting overrides the game applies during each turn remains unverified.
Shop ownership tint and animated character materials need separate validation.

### In-game interface

The English in-game UI archive, `files/game/langEN/game_board_EN.arc`, contains
107 BRLYT layouts, 455 BRLAN animations, 335 TPL images, and six font resources.
Layout `ui_game_003.brlyt` references the four 18 × 18 suit images used in
the player HUD. The layout has a 640 × 480 canvas. Its suit panes display each
image at 17 × 15 units, with centres 18 units apart in spade, heart, diamond,
club order. The first UI integration reads suit ownership from the
existing `PlayerState` and preserves the suit-flight animation targets and
accessible labels. Other status fields and turn commands still use the branch’s
existing components. The exact placement, animation, fonts, and compositing of
the complete HUD require a comparison against Wii frames. To generate the
layout JSON and HUD images in `.runtime/fortune-street-ui/`, run:

```sh
python3 tools/fortune_street_ui.py --archive "/path/to/VANILLA-FILES/files/game/langEN/game_board_EN.arc"
```

### Gameplay camera

For the verified US executable (`ST7E01`), the importer reads the planar camera rows and
projection constants directly from `sys/main.dol` and writes them to
`index.json` under `game_camera`. A graphics-only dump or a different executable
can still supply graphics. In the verified build `GameBcamera::GetCameraParam`
reads a table selected through the pointer array at Wii address `0x80453928`.
The planar table starts at `0x80453508`.
In the supplied US build, `ModeAvatar` selects row 1 and `ModeDice` selects
row 5. For a standard planar board, their records give the following values:

| Camera mode | Eye distance (Wii units) | Elevation | Image-up offset (Wii units) | Retention per 1/30 second |
| --- | ---: | ---: | ---: | ---: |
| Avatar follow | 82 | 58° | −0.4 | 0.85 |
| Dice | 67 | 36° | 10.5 | 0.97 |

Both use a 35° vertical field of view. The original near and far clipping
distances are 10 and 3500. A 64-unit step in an FRB board becomes 10 native
scene units in `GameTileMap::CalcTilePos` and four units in this web board,
so distance and translation scale by 0.4. Elevation, field of view, and
per-second smoothing carry over without scaling. The camera looks along
the planar board's axes as the focus moves between squares. The offline
viewer offers both framings at the models' native scale.

Visual validation needs to cover the full composition. A mesh can have the
correct vertices and still look different if the texture combiner, transparency,
lighting, camera, or animation playback differs. An isolated mesh comparison
tests the exporter. A matching frame followed by a matching turn sequence in
Dolphin tests the assembled presentation.

### Playable Castle Trodain

The 3D renderer identifies Castle Trodain by the 29 square IDs, positions,
types and suits in the converted board. When a mod replaces a tile in place,
its `custom_vars.presentation_base_type` names the original square type.
The 3D renderer checks the original ID and coordinates before accepting the
replacement. Closing Bell uses the imported special-tile foundation and shadow
with its own enamel face and brass bell model. Its minimap icon sits in the
same grid as the imported icons.

The supplied `torodeen.frb` matches
the conversion fixture byte for byte. Its grid aligns the town scene
(`bg101`) at web coordinates (16, 0, 16). The scene carries its own root
translation of (0, −60, −110) in Wii units. The English background archive
provides 33 models for 56 placements. The importer reads the scene timeline,
including prop animation, texture scrolling and material color animation.

The square objects, signs, shop prices and die use the shared English board
archive. Prices select digits from the Wii texture atlas. Shops use the seven
native building ranks, with rent thresholds of 50, 100, 300, 1000, 3000 and
5000 from the US executable. The district and owner select the corresponding
Wii texture patterns. Input, shop ownership, rent, movement and dice results
still come from the Road to Riches game server.

Guest B, Diddy Kong, Birdo and Donkey Kong use their original weighted models and
character animations. The Mii uses Guest B’s face profile from the US executable
and the Wii face-resource archive. The client attaches the head to the animated
body and uses the native costume, skin tone and standing positions at the bank.
The native scene renderer translates supported GX material stages into shaders.
The current town has 360 textured meshes, of which 208 use the translated GX
material and 152 use the primary texture as a fallback.

The English board layout supplies the four-player HUD and the shop inspector.
The map, dice, route arrows, shop-rank art and venture illustrations use original
resources. This is the reference-comparison phase; a future art pass will replace
them with project-original assets without changing the established UI geometry.
Input menus retain the actions provided by our server. For example,
our fifth venture card grants a Suit Yourself card, so its illustration comes
from Wii card 89. Our arcade, financial choices and victory conditions follow
the existing server rules.

### Selectable asset packs

The web build selects exactly one asset provider with
`VITE_GAME_ASSET_PACK=reference|project|none`; omitting the variable selects the
reference comparison pack. An unknown explicit value fails the build instead of
silently packaging reference material. The compile-time Vite alias makes the
unselected providers unreachable, so a project or no-art release does not bundle
files from the local reference extraction even when that extraction exists.

UI code requests typed semantic roles such as `venture.back`, `shop.rank.3`,
`portrait.birdo`, `suit.heart`, `finance.confirm`, and font-sheet or manifest
roles. Only the reference provider knows the extracted Wii filenames. A custom
pack is data-driven: place files below `web/src/assets/project-pack/`, map roles
to relative custom filenames in `manifest.json`, and select `project`; no
TypeScript edit is required. Text resources such as font metrics and shop names
may be supplied inline in `texts` or as relative JSON/TXT paths in `textFiles`;
scene and material JSON used by the 3D adapter are ordinary URL-backed `assets`.
The project pack has no
implicit reference fallback. The `none` provider returns missing assets so the
same UI logic exercises its CSS, SVG, and text safety fallbacks.

From the worktree root, install the web dependencies and the pinned, MIT-licensed
weighted-model converter once. The importer uses Python 3 and Node.js. It reads
the unmodified US disc extract and writes generated bundles under the ignored
`.runtime` directory.

```sh
pnpm --dir web install --frozen-lockfile
mkdir -p .runtime
git clone https://github.com/WiiListZ/mkwii-advanced-editor.git .runtime/char-export-reference
git -C .runtime/char-export-reference checkout --detach 66211a5d3a61178f9f3a674474040b08a1b41636
ln -s ../../web/node_modules .runtime/char-export-reference/node_modules
python3 tools/prepare_fortune_street_trodain.py "/path/to/VANILLA-FILES"
```

Start the server and browser using the Local preview commands below. A fresh
checkout without local game files uses the existing graphics with the same
server inputs.

For the turn comparison, a local server with seed 49 and one human reproduced
the turn played from Dolphin's Castle Trodain save slot 05. Guest B rolled five
at the bank, passed the arcade, and bought the District D Lens shop on square 5.
Both games showed 570G for the shop, 630G cash, 112G rent and 1200G net worth,
then handed control to Diddy Kong. A separate four-AI match reached the
10,000G target in 215 turns. Its server trace recorded landings on all 29 squares
and exercised rent, purchases, investment, shares, ventures and the arcade.
In browser checks, six recorded events displayed their expected values and their
buttons sent an acknowledgement for a venture reveal, arcade intro and result,
stock price change, rent payment and promotion. Those checks used fresh board
state and the recorded event payloads. Frame comparisons are made separately at
the equivalent pre-roll, die, route, landing, purchase and handoff phases.
At 780×448, normalized grayscale template matching put the 190G and 470G shop
signs respectively 3 and 5 pixels to the right and both 8 pixels lower in
the browser pre-roll frame. A patch on the fountain was 4 pixels lower with
no horizontal offset. These measurements describe those three image details.

### Local Wii sound effects

The Trodain preparation command also extracts 17 effects from the named
NintendoWare entries in `files/sound/Itast.brsar`. To regenerate only the audio,
run `python3 tools/import_fortune_street_audio.py "/path/to/VANILLA-FILES"`.
The importer resolves RSAR symbols through their RWSD notes and RWAR wave banks,
decodes the RWAV DSP-ADPCM samples, and records the original symbol, archive
gain, duration, peak, and native loop point in the generated manifest.

The reference graphics pack automatically selects these effects when present.
Set `VITE_LOCAL_FORTUNE_STREET_AUDIO=0` to turn them off or set it to `1` to
use them with the project graphics pack in a local preview. Source media,
decoded WAVs, manifest and the resulting audio-enabled build stay local.
The normal build selects an empty audio pack. A trusted keyboard or pointer
gesture unlocks audio. Local navigation and successful input send play the
menu cues. Live presentation beats drive shared dice, adjacent steps, finance
and card effects, and restoring a snapshot does not replay them.

The playable mappings cover dice shake, throw and roll, adjacent steps, suit
pickup, menu cursor/confirm/cancel, Venture window/cursor/reveal, shop purchase,
bank sale and investment, rent payment and stock-price direction. Rent uses
the archive's small payment sound because the Wii tier thresholds have not
been established. The importer preserves the samples and archive gains.
The dice shake loops at the sample’s original loop point until the spin ends. Background music, voice, Wii mixer behavior, and unused arcade sounds
are outside this audio pack.

### Castle Trodain turn UI and motion

The game renderer identifies the native board to the client so it can select
the English HUD and the matching camera, roll and input presentation. At the
780×448 reference size the four seats occupy roughly x=500–730, y=240–389.
The upper-left action menu exposes Roll, View board, Sell stocks, Manage shops
and Other. View board is local inspection. Shop, trade and auction submenus
send the existing server actions. The separate yes/no strips appear at the
same upper-left anchor for stop and purchase. The purchase phase replaces
the four rows with the buyer’s asset summary and the district share strip.
The source-labeled `B Toggle asset display` control is a real pointer and
keyboard action that hides or restores both financial overlays while leaving
the shop card and purchase decision visible. Prices, holdings, available undo
and the accepted choice come from the server.
The venture selection grid uses the original card frame and Slime backs.
Server ownership and legal selections determine which cells can be picked.

The status pane uses the two original dark strip images over the seat color,
the IA4 missing-suit plate, and the English name font. Its cash and net-worth
fields index 20-pixel cells of the vertical IA8 texture `ui_number01.tpl`.
Both values come from live state and align against separate right edges.
The English text uses the locally decoded font sheets. Reference-sized glyphs
scale with viewport height. The source share certificate uses RGB565. Dice
effects use the IA8 glint and C8 star with its RGB5A3 palette from the original
effect texture archive. The renderer positions and tints these particles
during the spin.

The first press starts the 16-frame native character windup. Its last pose
is the starting pose of the release clip for all four Trodain characters.
The mixer holds that pose while the die spins overhead, including any gap
between the player’s confirmation and the server’s roll result. The result
starts the authored follow-through.

The throw trajectory was sampled from consecutive Dolphin frames 1803–1837.
The camera moves back toward the board on release. The die drops into the
foreground, rebounds, holds the result, and slides into the movement counter.
The counter is docked by frame 34 after release, and the route indicators
return at about frame 52. Both the visual motion and the local presentation
barrier use the playback clock. Reduced motion shows the result directly.
The exported weighted body and head lift together on adjacent steps. In the
reference, frames 5412, 5416 and 5420 show takeoff, apex and landing.
The adjacent hop and its camera follow use those eight 60 Hz frames on Trodain.
Intermediate hops release the next route choice as soon as the actor lands.
The camera continues tracking across successive squares. The last step retains
the arrival pause and allows the camera to settle before the landing dialog.
Motion is visual and transitions between legal squares supplied by the server.

## Coordinated turn pacing

The browser now presents one foreground action at a time. Supporting movement
and camera animation run together; result panels finish their reveal, reading
hold, and exit before the next action becomes available. This is a structural
interpretation of the inspected Wii sequence, not a claim to reproduce exact
Wii frame timings. Financial rules, legal choices, undo, and decision ownership
are unchanged.

`PresentationPacer` in the experimental server emits revisioned
`presentation_beat` messages with a request ID and authoritative before/after
snapshots. Existing engine presentation barriers supply named results. Existing
state-notification boundaries supply turn, piece, venture-selection, and
otherwise unpresented state-change checkpoints. A change-of-suit tile rotation
or path bookkeeping alone does not add a foreground pause. No checkpoint is
inferred from log text. Logs accompanying a mutation are released after its
presentation; the die result and Lucky Roll amount cannot appear in the ticker
before their own reveals. The die caption and accessible description also withhold
the numeric result during its tumble.

`usePresentationDirector` owns the browser lifecycle. `presentationTiming.ts`
contains the timing profile and presented-state release points. Camera and piece
renderers and dice report their actual completion. Resolution from
the server and completion in the browser are separate queue gates. A local
result cannot disappear because an AI or another client acknowledged early.
Next decisions and the final game-over banner remain hidden until the current
presentation drains. Generic transaction results cover ownership changes,
investment, stock sales, transfers, and liquidation mutations that previously
only updated the board/HUD.

| Stage | Current normal profile |
| --- | --- |
| Turn introduction + camera | 900 ms minimum, then 120 ms release |
| Ordinary human/AI step | 300 ms with the camera; final arrival adds 400 ms |
| Die | 1400 ms toss/spin, 700 ms readable face, 350 ms dock (event dice fade instead), then release |
| Suit | Immediate HUD update; no collection beat, flight, or extra pause |
| Rent | Show rent and dividend HUD bubbles at 650 ms. Count the transfer from 650–1450 ms and dividends from 1650–2350 ms when present. |
| Rent reading | 800 ms before a human can Continue; AI reads for 1400 ms |
| Stock result | Reveal over 1400 ms, then 800 ms human / 1600 ms AI reading |
| Promotion | Reveal over 2400 ms, then 900 ms human / 1800 ms AI reading |
| Venture explanation | 600 ms reveal, then 800 ms human / 2600 ms AI reading |
| Other transaction results | 1000 ms reveal, then 1400 ms automatic reading |
| Result exit | Usually 250 ms |

Human reading/choice time after Continue unlocks is unlimited. Readable holds
remain under reduced motion while spatial movement can be shortened. Free camera
does not wait for disabled follow motion. Shop expansion uses the shared movement
duration, so a slower step cannot collide with an expanding shop.

Cash animates between server values. Rent captures an additional authoritative
cash snapshot after payment and commissions but before dividends; the browser
never derives that snapshot by reversing a payment. The two HUD bubbles
appear together at the start of the transfer and remain visible during the
authoritative cash count-up. Multi-district price events preserve
unrevealed districts until their corresponding presentation. The engine still
owns all arithmetic and executes events in its original order.

### Ownership and recovery

A connected assigned browser negotiates `presentation_client` capability and
reports visibility every two seconds. For human-owned results the server prefers
that owner's visible browser. For AI results, the lowest-ID eligible browser is
the render driver. Visual readiness is accepted only from the driver's socket,
for the current request ID and lease generation. The existing owner-only
`presentation_ack` gate remains separate. AI skips its guessed decision and
presentation sleeps only in a negotiated session; legacy/terminal sessions keep
their existing protocol and timing. Legacy presentation requests are still sent
for AI/terminal ownership, including reconnects.

A hidden/disconnected driver loses its lease. Another eligible browser can take
over; with none available, bounded type-specific automatic timings allow AI
progress. A stalled visible renderer has a 20-second recovery limit. Human-owned
results never auto-confirm: that limit starts after the human confirms, rather
than counting time spent reading. Browser motion callbacks also have a bounded
four-second recovery margin. These are failure recovery limits, not normal pacing.

A reconnect or visible-tab return requests the current checkpoint, clears stale
queued presentations, and restores a static movement counter plus the active
beat if one remains. Hidden tabs do not accumulate an animation backlog. Replaying
a pending reveal does not execute or award the underlying event again. Held
Enter/Space events cannot confirm the following prompt, and result buttons stay
disabled until their readable phase. Renderer switching preserves the active
coordinator; WebGL loss retains the existing explicit “Use 2D view” recovery.

Adding `?pacingTrace` emits `rtr:pacing` browser events and console records for
request ID, revision, type, phase, and accumulated visible elapsed time. This is
an optional diagnostic, not a gameplay control.

### Pacing validation

Private, deterministic browser/server runs covered a complete Trodain round with
one human and three AI players, plus six-step movement/undo, multi-suit collection,
human and AI venture explanation → event die → winnings, promotion, and stock
purchase/price effects. The full-round trace asserts each presentation completed
before the next began. Rendered captures were inspected at 1600×1000 and 1280×720;
the continuous full-round recording is retained locally at
`.runtime/reviews/pacing/round.webm` in the main workspace.

The payment fixture transferred 89, then paid dividends 7/5/3, leaving cash
1718/1894/1803/1800. The six-result Lucky Roll paid 240 to human and AI, preserving
the separate 40 grid-line bonus. The promotion fixture advanced level 1→2 and
paid 449 before opening the bank's stock choices. Reconnects during movement dice
and pending winnings preserved the checkpoint without awarding rewards twice.

A separate deficit fixture displayed rent/dividends to a cash balance of -72
before exposing liquidation; selling six shares then presented -72→0. Recovery
checks used 4× CPU throttling, actual loss of both WebGL contexts and the offered
2D fallback, plus a simulated hidden tab during the human result exit. On return,
the browser resumed revision 13 directly and completed to the next human turn,
without replaying revisions accumulated while hidden. No page errors occurred in
the successful full-round, venture, promotion, or recovery runs.

All 770 Python tests, 96 TypeScript unit tests, and the existing promotion SSR
test passed, as did Ruff, TypeScript checking, and the production build. Tests
cover readiness/owner separation, stale driver leases, renderer timeout versus
human reading, coordinated legacy-client reconnect, authoritative rent stages,
queue completion in either order, and AI timing negotiation. The existing large
Vite chunk warning remains; the change adds no package dependencies.

## Unified screen framing and presentation refinement

### Matched-reference composition pass (September 9)

The user approved implementing the findings in `experimental_visual_review.md`
and requested Wii / before / after evidence with a fixed comparison state.
`7d80b0b` preserves the previous game source; `e8f7a7d` adds only its audit.

Automatic framing now uses a 32-degree introduction view at distance 25 and a
52-degree ordinary-play view at distance 28, interpolated over 450ms. These are
our tuned values, not measurements of Wii internals. Yaw stays fixed for WASD;
manual free-camera controls and wheel zoom remain available. Selection uses a
30–38-unit distance with space reserved for the right facts column. The active
figure is larger, turns toward its travel direction, raises its arms during a
hop and settles with a short squash. Center-to-center traversal still uses the
existing 300ms timeline; no extra square or suit wait is introduced.

Ordinary menus use larger type in tighter rows. Stop confirmation uses vertical
choices at left and current-square facts at right. Inspection clears when the
owning request or presentation changes, so a canceled picker does not leave an
unrelated property card in subsequent actions. The spent die is hidden during
stop confirmation. Tumble size and arc are viewport-relative and the final face
remains directly toward the camera. Cash and worth occupy most of each HUD row;
semantic labels and hover descriptions remain. During shop selection, only the
active player's strip remains beside the shared property/stock information.
Camera and renderer controls are available through Tools. Brighter fill lighting
and quieter grout increase ownership and board-symbol contrast.

The initial board registers pending SVG image loads through a texture-readiness
context. After they settle and two rendered frames can receive the materials,
the board signals readiness. A preparing overlay covers initial loading, while
the presentation director's elapsed clock is paused. The introduction therefore
gets its full reading time after artwork appears. Image errors settle their
ticket; renderer errors retain the explicit 2D fallback. Keyboard navigation
tracks readiness/visibility changes and leaves fallback controls operable.

Local three-way evidence lives at
`.runtime/reviews/reference-comparison-2026-09-09/implemented/index.html` in the
main workspace. The paired runs use the same 1280×720 viewport, saved Trodain
state (including deck order), inputs and one-step route. Full authoritative
before/after snapshots match at every captured beat. The report includes a
fixture hash, capture script, timing records, unretouched stills and two local
replays with action-alignment controls. Wii stills show corresponding phases
from the supplied video; they are a different match. Background scenery is
still outside this pass.

Validation: 770 Python tests, 109 TypeScript tests, three SSR tests, Ruff and the
production build passed. Chrome checks covered the real introduction → picker
→ die → movement → stop → payment sequence, and keyboard flows through menus,
investment, negotiation, trade, stocks, liquidation, venture, reporting, Tools
and 2D fallback at 1280×720 and 1600×1000. Reduced-motion checks passed. Artificially
delaying texture images verified that the introduction stays hidden while loading
and then receives its 900ms reveal. The existing large-bundle warning remains.

The next visual pass rechecked native playback of the reference from 40:27
through 41:13. The observed pattern is a dark, vertical menu at upper left,
bright framed receipts centered above the board, large outlined gold amounts,
colored player strips, and a die toss above the active character. The user
requested this broader theme and animation refinement on the experimental branch.

`board3d/presentation.css` now owns presentation geometry, typography and entrance
accents, while `theme.css` retains the board and HUD base theme. The stale payment
right-padding offset was removed. Payments and stock changes share a centered
upper-screen receipt layout with readable white backgrounds; the board remains
visible during transfers. Secondary match/camera chrome recedes during result
beats. The redundant always-visible turn/status panel is hidden, and ordinary
square details appear only after explicit inspection.

Pre-roll actions use the reference's dark vertical menu and gold selection strip.
All existing actions remain separate and keep their response values. Financial
amounts and negotiation terms use centered, bounded dialogs with larger controls
and numbers. Final-stop confirmation is centered separately from the docked die.
The HUD uses larger balances and a colored active-player pointer. Trade's Continue
control moves into the selection footer, keeping the right property card clear
of player balances at 720p; free cursor movement and magnetic snapping are intact.

Turn banners are broad white strips with the player's color. Receipt entrances
settle over 300 ms, amounts have a short emphasis animation, and venture cards
arrive over 440 ms with a larger title, description and decorative emblem.
Promotion details and winnings have stronger number hierarchy. The die remains
camera-facing and uses its existing tumble/read/dock timing, with the toss at
33% of viewport height and a brief warm result glow. Reduced-motion preferences
remove the new spatial/scale effects. No server rule, presentation barrier,
reading hold, movement chaining or suit-collection timing changes in this pass.

Browser review covered actual private-server payment/dividend balances, a full
AI round, promotion followed by stock buying and price changes, venture card →
event die → winnings, reconnect, 2D fallback, and reduced motion. Financial dialogs
were measured for horizontal/vertical centering and viewport bounds at 1280×720
and 1600×1000. Review corrected die/stop overlap and old compact typography rules.
The final payment checks verified centering and HUD clearance, and the final
trade checks verified footer placement. The 770 Python tests, 105 TypeScript
tests, three SSR rendering tests, type check, production build and Ruff passed.

## Free square cursor and selection panel

The selection pass follows the supplied Fortune Street Wii video at 43:35.
Playback from 43:28 through 43:59 shows a freely movable bracket cursor, magnetic
snapping near shops, a wider board view, a separate property-details column,
district stock holdings, and previous/next-shop shortcuts. The user explicitly
requested free cursor movement; square-by-square focus alone is insufficient.

`SquarePicker` owns the shared instruction, details, confirmation and navigation
controls for investment, buying, selling, auctioning, trade properties,
liquidation shops and generic square destinations. Its eligible IDs and response
values remain the existing server choices. Cannon targeting still selects a
player rather than a square and keeps its existing flow. The existing amount,
negotiation and trade-terms widgets retain their state while the selection panel
replaces their selection-stage presentation.

In the 3D view, held WASD/arrow keys move a continuous cursor on the board plane
at 12 board units per second. Pointer motion raycasts to that same plane. Within
1.35 units of a shop center, the displayed brackets ease onto its center; the
underlying cursor remains free to leave the snap radius. Empty space clears the
selected ID and disables confirmation. Unavailable shops remain inspectable with
their original colors and an explicit unavailable message. Generic destination
choices can snap to all square types. Q/E cycles legal choices and reframes them.
Escape follows the existing cancellation or previous-step behavior; it does not
cancel mandatory generic destination choices. Blur, hidden tabs and the reporter
clear held input. The 2D fallback uses spatial square navigation and the same
confirmation panel.

The camera transitions into a wider selection view over 400 ms, reserving the
right column for details and player balances. Continuous cursor movement only
pans the board near viewport edges. Leaving selection restores the prior camera,
including after reconnecting while a choice is pending. Reduced motion removes
camera and magnetic easing. The miniature shop uses a persistent, demand-rendered
canvas so crossing empty space does not continually recreate WebGL contexts; a
failed preview renderer leaves the facts and controls usable.

Rendered Chrome checks at 1600×1000 and 1280×720 covered free movement, magnetic
snap, pointer inspection of unavailable shops, disabled confirmation in empty
space, Q/E, switching renderers, reconnect, and reduced motion. Full private-game
flows verified investment selection/change-shop and an authoritative 20 gold
investment, buy/sell confirmation and back, auction cancellation, and trade
selection limits with previous-phase preservation. Layout review corrected
report-button overlap and kept the property panel above the player HUD. Tests
cover snap boundaries, tie-breaking, legal-choice cycling, initial focus and 2D
navigation. The existing rules, movement pacing and public preview sessions are
unchanged by this pass.

## Immediate suits and camera-facing dice refinement

On 2026-09-07 the user approved removing the delay when passing suit squares and
removing the flying collection token. This supersedes the collection wait in the
original pacing proposal. `585dc5b` preserves the preceding pacing implementation.

Suit-only state changes (including wild suits, undo, and rotating suit tiles)
now publish immediately without an additional presentation checkpoint. Collection
notifications from older servers do not start an effect in the browser; older
coordinated suit beats release immediately. Standard HUD slots use the new
authoritative count directly. A collected wild suit appears as a small wild icon
and count beside them, so removing the flight does not remove its visible feedback.
The flight overlay, delayed slot pulse, and their unused helpers/styles are removed.
Normal step animation and the final stop/landing pause remain unchanged.

A fresh browser playback review around [40:28–40:36](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=2428s)
inspected the die moving in an arc, spinning, and stopping with its six face square
to the camera. The experimental die follows that structure: a 1400 ms toss with
a short braking phase, then the existing readable hold and release. Its permanent
parent tilt is removed. Rounded corners are smaller, the body is white, and the
pips are darker/larger. Result and countdown faces remain square to the camera
for both movement and event rolls; zero and extended rolls retain their values.

The shared toss duration drives WebGL and CSS fallback. The outer screen-space
arc moves the whole die canvas, keeping the toss independent of the board camera.
Reduced motion omits the arc and spin while preserving the result hold and
server readiness gate. The caption remains hidden during the toss and the numeric
result is not announced before the reveal. These are presentation changes only.

Validation used an actual six-step human route, undo/recollection, multiple suits,
a wild pickup, venture/event dice, and AI rolls at 1600×1000, plus a 1280×720
reduced-motion CSS fallback run. No collection beat or flying token appeared;
the first suit's next choice arrived 3 ms after movement resolution. Captures
verified square-facing six and three results and immediate HUD changes. All
770 Python tests, 94 TypeScript tests, the promotion SSR test, Ruff, type checking,
and the production build passed. The successful browser runs had no page errors.
The motion recording is retained locally in
`.runtime/reviews/suit-dice-refinement/route.webm` in the main workspace.

## Chained movement and centered jumps

The user approved holding or queuing movement so successive hops flow together,
and asked for characters to jump between square centers. The prior version is
preserved at `bd8f12f` on the experimental branch.

`useMovementControls` buffers at most nine explicit WASD presses during an active
route and tracks held directions independently of operating-system key repeat.
Directions are resolved against each new server-authored `CHOOSE_PATH` prompt
using the current camera projection; the client never predicts legal square IDs
or submits before the current hop barrier clears. Diagonal chords keep the
existing 180 ms disambiguation window. Holding a direction chains matching legal
steps and stops when that direction is unavailable; a held direction cannot
become an undo. An explicit undo clears the preceding queue. Final arrival,
other prompts/results, reporting, and disconnection clear the movement session.
Blur or a hidden tab clears held/tapped input, with fresh input usable on return.
The bank, stock, promotion, venture, and stop decisions remain explicit.

Each 3D hop and its follow camera use the same bounded 300 ms linear traversal.
The camera no longer waits on an exponential tail after the character lands.
The server still waits for rendered piece/camera completion and executes every
pass effect. The final arrival retains its separate 400 ms settle.

The active character's ground position is exactly the authoritative square's
X/Z center on ordinary, special, shared, and owned-shop tiles. Hops interpolate
straight between those centers, without the old front-of-shop detour. Inactive
characters keep their separate side positions. Occupied shops compact into the
rear-left corner; their rent strip narrows toward the front edge to keep it clear
of the centered base. Occupied civic/mechanical models likewise leave the center
open. These are renderer transforms only.

Browser verification at 1600×1000 and 1280×720 exercised held horizontal movement,
a direction ending at a corner, taps buffered during a hop, undo/retrace, standard
and wild suit pickup, crowded shops, diagonal choices, blur cancellation and
fresh input on return, reduced motion, and the 2D renderer. Chained human starts
were 335–364 ms apart in the private local match, with no separate per-square
reading pause. Rendered captures confirmed centered endpoints and readable rent
labels. A separate run preserved the stop/card/event-roll/winnings sequence
and six AI hops (332–357 ms between starts) before the next turn. The full
770 Python tests, 100 TypeScript tests, one SSR test, type check,
Ruff, and production build passed.

## Detail refinement

Closer inspection of the reference turn at 40:33 showed heavy rounded tile
frames, clearly separated rent plaques, patterned shop roofs, striped awnings,
and strong ownership colors. The next material/model pass follows those cues:

- Raised beveled rim geometry surrounds an inset stone surface. The original
  four-unit tile footprint is preserved, including the bevel. The texture plane
  and SVG relief share one surface scale so icon edges remain aligned.
- Staggered paving replaces the initial uniform grid. Unowned shops have framed
  wood-grain price boards, slightly tilted for the follow camera, with readable
  faces on both sides. Longer values reduce their type size to fit the board.
- Owned shops have shingled gable roofs, ridge and eave trim, stone plinths,
  framed windows on every side, glazed doors, chimneys, and striped awnings.
  Ownership still comes exclusively from the authoritative owner ID.
- Neutral tone mapping preserves the saturated material colors. The light's
  shadow bounds follow the board diagonal, with a small normal bias to reduce
  surface artifacts. Shingle and awning textures are painted locally in canvas;
  no remote asset downloads are required.

Models live in `board3d/ShopModels.tsx`, generated materials in `textures.ts`, and
the rim geometry in `tileGeometry.ts`. All texture and geometry resources have
explicit disposal on replacement or unmount. The pass is reviewed in a separate
Python-server session containing a representative range of owned/unowned shops,
so visual inspection does not take over another open game's player slot.

The figure pass replaces the initial cone pieces with rounded merchant figures:
caps, boots, gloves, collars, large eyes, smiles, and numbered chest badges. A
small hop accompanies the existing movement interval, while turn changes ease
between active and inactive scale. Payment anchors follow the animated scale
and hop. Blinking, hopping, and interpolation respect reduced-motion settings.
`PlayerFigure.tsx` owns the procedural model; `PlayerPortrait.tsx` provides a
matching local SVG portrait without loading the Three.js bundle into the HUD.

Player cards pair those portraits with bright angled name bands and a separate
navy statistics row, following the reference's character-focused hierarchy.
Dark name text keeps the yellow and cyan bands readable. Cash, worth, level,
suits, commission indicators, and payment deltas keep their original data and
behavior. The follow camera now uses a 45-degree elevation so faces and shop
fronts are visible alongside the tile surfaces; reset and return-to-follow use
the same orientation.

`CivicBuilding.tsx` gives the bank and stockbroker stepped plinths, arched doors,
column bases and capitals, framed side/rear windows, cornice trim, and shingled
roofs. The bank has four columns and a clock; the stockbroker retains six columns
and a rising-market emblem. Both keep the tile label visible in front of the
building and use the original special-square identity and gameplay behavior.

Crowded-square inspection exposed overlap between an active figure and an
inactive figure. The active figure stays centered while inactive figures form
a separate row along the right edge. Two to four
players retain non-overlapping bases inside the original tile footprint. A
regression test checks those bounds and separation without mutating game state.

Owned shops have a more specific occupied-tile arrangement. The active figure
stands at the exact center, behind the narrowed rent strip, on a base fitted
to its feet. The shop moves to the rear-left corner at 40% scale while the active player is there; all
of its ownership and closure materials remain visible. Up to three inactive
figures keep a stable row along its right side behind the rent strip, whether
the active player is present or elsewhere. The compact footprint and its path
to full size both clear that row, avoiding figures crossing the building during
arrival or departure. This follows the readable occupied-shop
price in the reference frame around 40:46; the particular miniature-house
arrangement is an experimental interpretation. Custom parties that exceed the
four-player arrangement retain the previous general layout.

Shop transforms use smoothstep interpolation: 80ms to compact before an
arriving figure completes its step, and 160ms to expand. Expansion waits until
the shared adjacent step (300ms) has finished, avoiding growth into
the departing figure. A layout effect installs each transition before the
next rendered frame; a passive effect allowed one frame to apply the new target
using the preceding transition. Steps now follow straight center-to-center
paths, with the existing small vertical hop, for both human and AI movement. Reduced motion applies final poses
immediately. The live figure group remains the payment anchor, and both the
miniature model and the plaque retain their parent tile's inspection handlers.

`MechanicalObject.tsx` replaces the extruded flat drawings of Cannon, Roll On,
and Switch with solid procedural objects. The cannon keeps its green barrel,
grey carriage/muzzle and yellow wheels, with a recessed bore and wheel hubs.
Roll On uses a rounded six-sided die; its normal view retains the original
1/2/3 face arrangement, and opposite faces total seven. The switch keeps a flat
yellow circular face inside a dark separator and grey metal rim. Their shared
tile descriptor selects these models without loading Three.js into the main
application bundle. The 2D renderer and minimap retain the approved SVG artwork.

These three models sit toward the back of their tile, with the fitted label on
the front surface, following the established bank layout. The placement was
corrected after an actual render showed the taller die and cannon covering the
old label position. Model hits bubble through the existing tile inspection and
eligibility handlers; the geometry does not add a new gameplay action.
An occupied-tile fixture also exposed overlap with the full-size figure and its
base. The final 1.35-unit die and the switch sit toward the rear left, while the
cannon sits farther back. This reserves space for the existing figure positions
without moving a player's authoritative square or changing the model at turn
handoff.

The additional reference frame at 41:55 reinforces the contrast between solid
board objects, deep tile frames, compact player cards and gold selected menu
rows. The procedural mechanical models apply that physical style to the
project's existing icon identities; these particular square types are not
depicted in that Trodain frame.

The standing suit visible in the same reference frame informs the next object
pass. Suit and change-of-suit squares use a thick, rounded, upright extrusion of
the existing `SuitShape`, with a faint matching mark on the tile beneath it.
The fitted suit label stays on the front surface; change-of-suit retains its row
of all four miniature suits. The token sits toward the rear left to leave room
for the player figure and gently turns and floats. This motion is an experimental
interpretation, since the reference player failed during the attempted motion
review; its exact speed is not claimed to match the Wii game. Reduced-motion
mode uses a stationary orientation.

`SvgReliefParts.tsx` shares SVG parsing and geometry disposal between these
upright tokens and the existing flat reliefs. Upright suits use a deeper bevel
and smoother material; other reliefs retain their previous geometry defaults.
Each suit's projected collection anchor follows the raised token, so the shared
collection effect starts at the visible object rather than the tile center.
The 2D renderer and minimap continue to use the original suit artwork.

The die reference at 40:34 shows a continuous white body with dark pips and a
visible side face, floating without a surrounding panel. `PhysicalDie.tsx`
applies those details to the shared browser dice presentation: rounded solid
geometry, a slight display tilt, directional lighting, and a small original-roll
caption. The authoritative result rotates toward the viewer; opposite standard
faces total seven. The existing pip patterns also support board rolls of seven
through nine, and every face becomes blank when movement reaches zero.

The roll phase, original result, remaining count, and timers stay in `BoardDice`
outside both board renderers. Switching renderers does not restart a roll. The
small die canvas is prepared invisibly before the first roll and uses on-demand
rendering while idle or settled. Its fixed orthographic bounds and CSS canvas
sizing keep the complete die visible while its HUD container changes size.
Geometry is disposed on unmount. Reduced motion disables the tumble; WebGL
failure or context loss falls back to the existing CSS cube without taking down
the board. The 2D view continues to use that cube directly.

## Renderer and state boundary

The browser uses Three.js 0.185 and React Three Fiber 9.7. `BoardScene.tsx` is a
lazy-loaded scene behind the existing `BoardPanel` interface. The existing SVG
renderer remains available through **2D view**, including a WebGL failure
fallback. `?renderer=2d` starts with that renderer. Both renderers use the
experimental interface theme on this branch.

The board JSON and financial calculations are unchanged. The sequence refinement
below adds roll and Lucky Roll result barriers through the existing event
acknowledgment protocol. Authoritative board coordinates map to
the Three.js X/Z plane; elevation exists only in the renderer. All tiles retain
the four-unit footprint, including negative and fractional coordinates.

`boardTileArtwork` reuses the existing SVG components and shop-price calculations
as local textures. Shop tiles have district-colored edges, slate paving, and
wooden price signs until purchase. Owned shops show a colored building and a
shallow physical rent plaque at its front. The navy enamel face uses bold,
right-aligned cream numerals, following the clearer reference frame around
40:46. `ShopRentLabel` fits the complete formatted value to the available width
and uses the existing `currentShopRent` calculation. Its texture is unlit so
lighting and roof shadows cannot obscure the financial label.

The closed-shop crescent and longest remaining duration move from underneath
the 3D house to the plaque's left side, with singular/plural turn text and the
existing neutral-grey rent treatment. The model retains its grey roof and
awning while closed. `ShopRentPlaque` owns its rounded geometry and disposes it
on unmount; the face uses the shared texture lifecycle. The original 2D shop
artwork and minimap remain unchanged. The bank and stockbroker have procedural columned models.
Special-square silhouettes are extruded from the approved SVG paths; stroked
paths become rounded raised lines. Unknown/custom types retain their label and
value on a raised tile. Shared SVG `currentColor` values are resolved before
creating the geometry.

Player pieces are procedural colored figures. The active player is larger;
other players on the same square have separate positions. This is a complete
playable visual prototype, with simple models rather than a final character or
environment asset set.

## Camera and interaction

Keyboard navigation is shared across the entire browser UI: turn actions,
stop/undo, buyout and event choices, building/renovation menus, auctions,
investment, property offers, trade steps, liquidation, result dialogs, connection
controls, Tools, camera controls, and the report form. WASD and arrows move the
visible focus using control positions; at an edge they wrap in document order.
Enter or Space activates only the highlighted control. Mouse hover and native
Tab focus update the same highlight. The old immediate A/S/D response shortcuts
are removed from menus, including their key labels. The turn menu uses a gold
fill; other controls use a gold focus outline without replacing their existing
selection or transaction styling.

`KeyboardNavigation.tsx` installs `uiKeyboardNavigation.ts` during layout, before
screen-specific key listeners. It gives the foreground modal, Tools, square
picker, or current action panel ownership of input. Enabled, visible native
controls are discovered inside that scope; disabled and resolving controls are
excluded. A small keyboard-only hint describes the current input mode. Selection
is refreshed when controls or stages change. Held confirmation cannot carry into
another prompt, and held directions stop at a new request/stage. Tools and the
reporter suspend movement input. This changes input presentation, not legal
choices or protocol responses.

Numeric fields support A/D or left/right adjustment using their native step and
bounds, plus direct digit entry. W/S or up/down leaves the field for another
control; Enter submits a valid amount form or selects its next action. Select
fields use A/D for options and W/S to move between controls. Text fields reached
with WASD remain in navigation mode until Enter starts editing; Escape returns
to navigation. Clicking or tabbing into a text field retains normal typing.

The stock table, venture grid, board movement, and free square cursor keep their
existing directional behavior. Shift+Tab (or Tab outside a local match) enters their native button controls so WASD
can browse actions such as trade Continue, Max, and Cancel. Cycling Tab beyond
the last spatial-screen control returns to the table/grid/cursor. Enter on a
focused button activates that button, without also submitting the background
selection. Generic modal button navigation stays inside the active dialog.

The UI-wide pass was exercised in Chrome with protocol fixtures for all 22 input
request types, including an investment submission, complete trade proposal,
stock quantities, and held-key transitions. Rendered views were inspected at
1280×720 and 1600×1000, including the 2D SVG fallback. The production build,
109 frontend tests, 770 Python tests, and Ruff passed.

A reference camera review compared the turn introduction around 40:46, the
pre-roll menu around 40:48, and movement around 40:56 in the linked Wii video.
The introduction has a lower, more character-facing view; the menu and movement
raise the view to show more of the board's upper faces. Exact Wii pitch degrees
cannot be established from this footage alone. Our automatic camera currently
uses the fixed `[0, 24, 24]` offset, a 45-degree elevation, for follow and square
browsing. Following and district focus translate the camera; square browsing
widens its distance. These do not reproduce the reference's phase-dependent
pitch changes. Free Cam allows manual pitch changes. This review documents the
difference; it does not introduce new automatic camera poses.

- Follow mode tracks the active player or a stock-event district. Adjacent
  movement uses the existing local/AI timing distinction.
- Free Cam supports orbit, right-drag pan, and scroll zoom. Reset frames the
  whole board in free mode and restores the normal distance in follow mode.
- Square-selection prompts use the shared cursor and property card described
  below. The camera widens for browsing and returns to its prior view afterward.
- Click inspects a square; double-click confirms an eligible square in a prompt.
  Q/E and the Previous/Next buttons cycle through legal choices without raycasting;
  Enter or the card's confirmation button chooses the highlighted square.
- Movement keys are mapped through the current camera projection, so WASD
  corresponds to visible directions after orbiting. The server still receives
  the original square IDs and undo values. Final stop/undo remains an explicit
  button action.
- During local path selection, raised green arrows show the server's offered
  destinations and an amber arrow identifies an available undo. Their cream
  outlines follow the reference at 40:50. Native buttons projected over the
  arrows support pointer and keyboard activation; their captions and accessible
  names use the same camera-relative key mapping as movement input. A stationary
  hit target and caption remain separate from the mesh's gentle floating motion.
  The guides disappear while a response is pending, another modal owns input,
  the reporter is open, or the player reaches final stop confirmation. Spectators
  and other players never receive these controls. The original 2D path input
  remains available when switching renderers.
- Invisible DOM anchors project square and player locations into screen space
  for the existing suit-collection and payment effects. The minimap, dice,
  presentation queue, inspector, and action controls remain shared.
- Reduced-motion preferences disable piece interpolation and camera damping.
  Textures, procedural geometries, and orbit listeners are disposed on unmount.

## Experimental theme

`board3d/theme.css` scopes the branch's interface treatment to `theme-tabletop`:
navy panels, warm cream text, gold frames and primary buttons, and player-colored
HUD cards. Stock, venture, payment, and promotion surfaces use the same palette.
Tile textures and special-square backgrounds are intentionally part of this
experimental art direction. The minimap keeps the established production icon
and ownership conventions.

Player cards use a compact colored name band above the financial row. Their
minimum height is 64 pixels, or 60 pixels on windows at most 820 pixels high,
with four-pixel gaps. Smaller portrait and padding dimensions reclaim board
space while retaining the existing text sizes, cash, worth, level, suits,
commission stars, and position labels. Payment and suit effects continue to
measure their targets from these live cards; camera framing is unchanged.

The same local player portraits appear in rent transfers, dividend recipients,
stock ownership summaries, stock-price changes, and promotion ceremonies. Their
sizes and placement belong to each panel; the HUD's absolute positioning is
scoped to HUD cards. Player names and an accessible stock-finance group retain
the identity information independently of the decorative portrait.

Stock-market rows use navy for ordinary districts and a gold fill for the
selected district. The district-color edge remains visible in either state.
This explicitly overrides the general button theme, which otherwise made all
rows look selected. Selection and transaction behavior are unchanged.

Stock, investment, and shop-offer number steppers share the
`financial-amount-stepper` presentation class: one rounded frame, navy end
buttons, a large cream number field, and a gold focus outline. Number entry
retains its native input type, keyboard behavior, validation, and existing
increment/decrement handlers; redundant browser spinner styling is hidden.
Direct trade/counter amount fields use the same colors and number size. Shop
summary values are larger, with tabular numerals, and selected-shop cards use
an inset navy surface. No amount calculations or request payloads change.

The native investment amount stage follows authored `ui_game_010`: its compact
capital window is centered high in the 640×480 canvas, whose outer and inner
panes are 162×68 and 135×34 source pixels. Financial context comes from
`ui_game_018_scene`, including Shop value, Capital remaining, ready cash, and
the selected district's share count and price. Direct numeric entry and the
existing increment, maximum, back, cancel, and submit actions remain functional;
the browser submits the unchanged `[square_id, amount]` response.

Native shop-oriented square selection uses a native wrapper around the shared
board cursor for investment, voluntary auction, buy-shop, sell-shop, trade
offer/request, liquidation, and `CHOOSE_ANY_SQUARE` prompts. The wrapper omits
the shared inspector's duplicate WebGL shop model when the native shop card is
covering it, while retaining the selected square's accessible text and facts.
It preserves pointer selection, directional navigation, cycling, Enter confirm,
and Escape/back behavior, while sizing the right-side holdings and shop card to
the authored `ui_game_018_scene` 640×480 composition. `CHOOSE_ANY_SQUARE` uses
this native presentation when its selected square is a shop; legal non-shop
selections retain the shared picker's existing detail presentation. Buy and sell amount phases retain
their canonical tuple responses inside the source-white finance window style.
While a native picker is focused on a shop, the persistent four-player HUD and
five-cell district strip yield to the selected shop card and the current
player's compact asset summary, matching the source picker composition. The
explicit cycle, confirm, and keyboard-help controls remain operable with a
subdued treatment and regain full contrast on pointer hover or keyboard focus.

Cannon targeting follows the dedicated `ui_game_030` composition: up to three
portrait-led target cards sit at the authored -138, 0, and +138 horizontal
anchors beneath the English `Target who?` prompt. Vacant-plot construction and
renovation use the archive's `Build what?`, `Renovate into what?`, and canonical
building names while preserving the server-provided option set and values.
`SCRIPT_DECISION` is a Road to Riches extension with no one-to-one Fortune
Street layout or message ID; it deliberately uses the same native message and
choice-strip language while displaying the server-authored prompt and labels.

On desktop windows at most 820 pixels high, the exchange review uses tighter
spacing and places Back, Send Exchange, and Cancel Exchange in one row. Its
height cap leaves an eight-pixel minimum gap above the compact HUD. Longer
content retains the existing panel scrolling; the regular-height layout keeps
its original two action rows.

Venture-grid cells likewise use navy for open squares and gold for the selected
open square. Claimed cells retain their owner's color even under the cursor;
gold outlines show a potential line bonus without replacing those colors.
Coordinate labels inherit the appropriate light or dark foreground. After a
suit landing, the venture grid waits for the existing local suit-collection
presentation to finish before mounting, preserving the board-to-HUD animation
and preventing the grid's keyboard handler from becoming active beneath it.
This uses presentation completion, without an extra timer or protocol change.

At desktop widths of at least 1100 pixels, rent presentations reserve space for
the player HUD and its cash-delta bubbles, keeping every dividend recipient
visible. Smaller layouts keep the HUD behind the modal presentation so it cannot
cover the payment details. The shared HUD-width variable keeps the reservation
consistent with its responsive size. Presentation acknowledgment and financial
values continue to come from the existing client/engine flow.

## Local preview

Install browser dependencies with `pnpm --dir web install`. Start an isolated
backend from this checkout with the project virtualenv active:

```bash
PYTHONPATH=src python -m road_to_riches server \
  --board boards/conversion_tests/trodain/trodain.json \
  --humans 1 --ai 3 --host 127.0.0.1 --port 18766 --no-reporting
```

In a second terminal:

```bash
VITE_GAME_SERVER_URL=ws://127.0.0.1:18766 pnpm --dir web dev \
  --host 127.0.0.1 --port 15174 --strictPort
```

Open `http://127.0.0.1:15174/` and choose **Join Game**. These ports keep the
experiment independent of the ordinary game launcher. Reporting is disabled on
this temporary preview server. This branch can also run against any compatible
server using the connection form.

## Verification

A frame-by-frame follow-up reviewed a four-figure shop as the active player
left and undid the step. It caught inactive figures crossing the miniature
and a premature first-frame expansion. The stable side row and synchronous
transition setup removed those building overlaps in the recaptured sequence.
The final arrangement was also inspected at 1280 by 720, from an overhead
angled camera, and during reduced-motion departure and return. Geometry
coverage verifies unchanged inactive positions and clearance throughout the
house's size change. All 95 browser tests and the production build passed.

The occupied-shop pass was rendered with four figures on a closed shop whose
rent was 4,135, and with three inactive figures beside its full-size model.
Normal, close, overhead, and angled views were inspected at 1600 by 1000 and
1280 by 720. The rent and two-turn closure marker remained visible, and clicking
the miniature selected the correct square. Renderer switching and reduced
motion retained the arrangement. A one-step rent fixture exposed premature
building expansion during departure; recaptured movement after the delay/path
refinement cleared the model. Arrival, undo, and reduced-motion arrival were
also reviewed. The payment displayed the expected 89 rent, dividends of 7/5/3,
and net HUD deltas of -82/+94/+3. All 94 browser tests, type check, build, and
Ruff passed with no page errors in the final run. New geometry coverage checks
tile bounds, separation from the rent plaque and house, each active-player
assignment, finite fallback positions for larger parties, and both directions
of the curved shop step.

The financial-control pass was inspected in real offer, sale, stock, exchange,
and investment flows. At 1280 by 720, the revised exchange review measured
425 pixels high with no internal overflow, including the gold field, both cash
previews, and all three final buttons. The investment panel measured 374 pixels
at both 1280 by 720 and 1600 by 1000. An isolated browser review exercised stock
Max and keyboard decrement, a 9,999 shop offer and its negative cash preview,
sale-price entry, trade gold entry/cancel, and investment keyboard entry plus
minimum/maximum bounds. Submitting 95 produced authoritative shop value 285
from 190, cash 1,705 from 1,800, and the stock-price presentation from 12 to 13.
The 91 browser tests, type check, production build, and Ruff passed; the final
browser run had no page errors. A fresh attempt to play the reference beyond
41:35 encountered a YouTube playback error, so this pass follows the established
dark-menu/gold-selection cues already observed at 40:50 rather than claiming an
exact reconstruction of the Wii amount-entry screen.

The compact HUD was rendered on populated Trodain views at 1600 by 1000 and
1280 by 720, including a close view of the bank and neighboring rent plaques.
The four-card stack measured 268 and 252 pixels respectively, reclaiming 54 and
70 pixels from the previous layout. A real rent payment verified separate,
aligned cash-delta bubbles at both sizes. A diamond landing verified the suit
effect and subsequent venture grid; a level-23 player with four suits and two
commission stars verified the denser card contents. Portraits stayed inside
their cards and measured stat content did not overflow. The 91 browser tests,
type check, production build, and Ruff passed without browser page errors.

The renderer was reviewed in Chrome against the actual Python server, using
Trodain and the all-square-types board. The review included a complete roll,
movement undo, final stop, AI turns, opponent-shop selection and its offer dialog,
stock purchases and price-change overlays, rent with dividends, both follow and
orbit views, and switching renderers after a roll without replaying the dice.
The HUD and stock layout were also
inspected at 1280 by 720 CSS pixels.

The detail pass was additionally rendered in an isolated headless Chrome session
when the desktop was locked, using the separate QA backend. Screenshots at
1600 by 1000 and 1280 by 720 were inspected for owned shops, figure faces,
name/stat contrast, rent payment and cash deltas, and free/follow camera angles.
The session exercised movement, undo, final stop, rent, AI turn handoffs, and
reduced-motion mode without browser runtime errors. The browser regression suite
passed all 83 tests after adding crowded-square coverage, along with type
checking, Ruff, and production build. The revised bank and stockbroker were also
reviewed together on the all-square-types board.

The rent-plaque pass was rendered on a populated Trodain board at 1600 by 1000
and 1280 by 720. Ordinary rents, a 7,485 rent, a closed shop with 4,304 rent,
one-turn closure, and overlapping closures displaying three turns were checked
in follow, close, and panned views. The closure test exposed the former indicator
being hidden under the building and confirmed it now stays visible on the
front plaque. Clicking the plaque selected the matching shop; the original
2D crescent/count layout was checked after switching renderers. All 91 browser
tests, type checking, Ruff, and the production build passed without browser
runtime errors. Large values belong only to the private rendering fixture and
do not change investment limits or game rules.

The event-panel refinement was reviewed against additional video frames at
40:50 and 41:08. Actual Python-server fixtures exercised a four-suit bank
promotion, a 99-share purchase and price rise, and rent with dividends to three
players. The rendered review at 1280 by 720 caught and corrected portrait
positioning, missing selected-row contrast, and HUD overlap with the dividend
panel. A 1000 by 800 payment view was also inspected. All 83 browser tests,
type checking, Ruff, and the production build passed after the refinement.

The movement-arrow pass was inspected at 1600 by 1000 and 1280 by 720 against
the isolated Python server. A six-step roll exercised pointer movement,
diagonal choices, undo through both click and keyboard focus/Enter, an orbited
camera's revised key chord, 2D/3D switching during the same roll, reduced motion,
and final stop confirmation. The arrows disappear at final stop and movement
keys cannot confirm it. No browser runtime errors occurred. All 87 browser
tests, type checking, Ruff, and the production build passed. The additional
tests protect authoritative choice IDs, player eligibility, malformed payloads,
undo availability, and placement on negative/fractional coordinates.

The mechanical objects were reviewed on the all-square-types board through the
private server at 18768: a full-board view, a closer panned view, an orbited view
showing the cannon's bore and alternate die faces, and a 1280 by 720 layout.
Pointer hits on the cannon, switch, and die selected squares 17, 18, and 14
respectively. Switching to 2D confirmed that the original icons remained intact.
Additional fixtures at 18769 checked active and inactive figures on the new
objects, including side views that exposed and corrected the initial overlap.
All 87 browser tests, type checking, Ruff, and the production build passed with
no browser runtime errors during the review.

The standing-suit and venture pass was reviewed at 1600 by 1000 and 1280 by 720,
including occupied tiles, an orbited camera, reduced motion, and switching back
to the original 2D artwork. A private server fixture exercised an actual diamond
landing and collection: the venture grid remained absent while the token flew
to the HUD and appeared after the collection effect ended. A partly claimed
grid verified all four owner colors, keyboard navigation, a disabled claim on
an owned cell, and a four-cell line preview. Claiming that line awarded the
expected 40, then the venture card and AI turns resolved normally. The same
review observed a change-of-suit updating its raised token and tile artwork.
All 87 browser tests, type checking, Ruff, and the production build passed.

The solid die was reviewed at 1600 by 1000 and 1280 by 720 using deterministic
private-server rolls of nine and six. Timed screenshots verified the first
tumble, result orientation, and travel to the movement position; the initial
review caught and corrected delayed canvas startup and transient cropping during
resizing. A nine-step route exercised each countdown face, zero, undo, reload,
and renderer switching. A forced context loss retained the CSS die and usable
board, and switching back restored the solid model. A reduced-motion Lucky Roll
fixture with a longer AI delay verified the stationary event reveal, hold and
disappearance. All 89 browser tests, type checking, Ruff, and build passed;
the new tests check camera-facing result geometry and extended/zero pip counts.

The following records the earlier `ab264f8` roll-barrier pass; its guessed AI
timing and suit-queue clearing are superseded by coordinated turn pacing above.
The solid-die review reproduced existing timing reports `road_to_riches-j54f`
and `road_to_riches-t02r`: at the normal AI delay, subsequent play interrupted
the event die. The experimental sequence refinement now places a `dice_rolled`
presentation barrier after every movement or scripted event roll. Its data
contains the authoritative value and purpose; the engine waits for the owner
before processing movement or sending the result back into a card script.
The browser acknowledges movement after the 760ms tumble and 360ms settlement,
and event rolls after the tumble, 1000ms hold, and 240ms fade. Renderer switching,
reduced motion, and CSS/WebGL fallback share those completion semantics.

Each request ID starts one animation. A reconnect during a pending roll restarts
that presentation from its authoritative data, including event dice; a reconnect
after completion still restores static movement count without replaying it.
Static `dice` updates are sent after the barrier, avoiding a premature corner
result before the center tumble. The terminal acknowledges after painting its
text result. The AI client waits at least 1.35s for movement or 2.25s for event
rolls, retaining longer configured presentation delays. Durations remain client
policy rather than engine rules or protocol payloads.

Lucky Roll transfers the unchanged 40-times-roll amount after the roll barrier,
then presents `lucky_roll_result` with value, multiplier, and amount. A navy/gold
panel shows the recipient portrait and winnings until the owner continues;
AI owners use their existing readable presentation delay. Starting a barrier
retires the completed browser input prompt so the old venture grid cannot
reappear behind its roll or winnings. A blocking presentation also clears pending
nonblocking suit-collection effects: a fast AI can collect several suits before
their animations finish, and that backlog must not hide a card or payout until
after the AI has acknowledged it. Authoritative collected suits remain in the HUD.
These changes remain experimental; the
two queued main-branch reports remain open until that workflow integrates them.

The sequence pass was rendered at 1600 by 1000 and 1280 by 720 against a private
backend with the normal AI delay. Checks covered a human roll, reconnect during
its pending animation, a full six-step route, a lost die WebGL context, 2D
reduced-motion event dice, and reconnect while winnings awaited Continue.
The final browser run asserted that the stale venture grid was absent and that
the AI's card, full event roll, and owner-only winnings panel were each visible
before the next turn. This caught and corrected the suit-effect queue backlog.
The six-result fixture paid 240 to both human and AI, with the human's separate
40 line bonus preserved. All 762 Python tests and 91 browser tests passed, as did
the production build, type check, and Ruff; the final browser run had no page
errors. A focused terminal regression also verifies that a delayed dice repaint
callback cannot acknowledge a newer winnings panel.

A warm, stationary Trodain view at 1600 by 1000 with device pixel ratio 1 was
sampled for 120 animation frames in headless Chrome on this machine's Apple M1
Metal renderer. Frame intervals were 16.7 ms median and 16.8 ms at the 95th
percentile after the civic-building pass. This is a local rendering spot check;
larger boards, high pixel ratios, and lower-end devices need separate profiling.

Automated coverage in `board3dGeometry.test.ts` protects board coordinates,
district focus, co-located players, legal selections, and camera-relative input
without changing protocol values. The existing browser tests and Python suite
remain the regression gates. Build the client with `pnpm --dir web build`.

The first-pass verification passed 758 Python tests and 82 browser tests, Ruff, and
the production build. The Three.js scene is loaded as a separate chunk; its
size still triggers Vite's default 500 kB advisory. React Three Fiber currently
also emits a Three.js `Clock` deprecation warning. Neither prevented rendering
or interaction in the reviewed Chrome sessions. Low-end GPU and mobile-device
performance have not been measured.

### Board-plane selection brackets

The selector projects all four corner brackets and their legs from the same
horizontal plane, just above the tile surface. It no longer uses the screen
bounding rectangle of a volume enclosing the building. SVG strokes preserve
legibility while the projected vertices follow board perspective and camera
motion. Free cursor travel, nearby-square snapping and confirmation are unchanged.

### Basic experimental courtyard

The approved background pass adds warm stone paving beneath the board, quiet
lawns, low perimeter walls, clipped shrubs and a distant gatehouse with slate
roofs. The layout derives from board bounds; all raised scenery stays outside
the playable footprint. Paving only joins nearby squares that are actual board
neighbors. Board coordinates, camera profiles and selection rules are unchanged.

`Courtyard.tsx` generates one deterministic 2048px ground texture per board
layout. It reuses that texture across ownership/cash/state snapshots and disposes
it when the scene unmounts. Masonry, foliage and window details use three instanced
batches; the background adds no lights, shadow maps, animation loops or downloaded
assets. Existing board shadows fall on the ground. Scenery has no input handlers.

Matched before/after renders and frame measurements are retained locally in
`.runtime/reviews/courtyard/` in the main workspace. Baseline is `34247e0`.
The checks use the same Trodain state and viewport, covering introduction, menus,
square selection, camera tracking and free orbit. Measurements are local Chrome
frame-interval samples, not a guarantee for every device or larger custom board.

The follow-up skybox uses a static, generated 2048×1024 panoramic sky with soft
clouds and a pale horizon. `SkyBackdrop.tsx` attaches it as a Three.js background;
it is not an additional lighting environment. Distant fog blends the ground into
the horizon beyond the normal board views. Normal downward-facing play cameras
remain dominated by the courtyard; the panorama surrounds the scene for wider
views. Sky resources are created once and disposed when the renderer unmounts.
Free Cam can now tilt down to roughly five degrees above the ground, allowing
inspection of the sky and horizon. Follow and square-selection camera profiles
retain their existing limits and framing.

Validation: 109 TypeScript tests, type checking and production build passed.
At 1280×720 and 1600×1000, before/after samples stayed near 16.7ms median and
16.8ms 95th-percentile frame intervals during ordinary play, cursor/camera
tracking and orbit. No interval exceeded 33.4ms in those 239-frame samples.
High-DPI checks on Apple M1 Metal used a 2800×1750 render buffer and also remained
near 16.7ms median. Texture caching and confirmation after orbit were verified.

## Complete-match audit fixes and existing-card presentation (September 9, 2026)

The latest pass keeps the five-card deck and basic AI strategy unchanged. The
reference at 41:25–41:37 shows a centered card grid, a tall illustrated card over
that grid, an independent explanation below it, and the effect after the card
is dismissed. The experimental UI follows that sequence with original SVG art
for the existing cards. Keyboard selection, line previews, ownership markers,
and the explanation's explicit confirmation are retained. The card text is
not published to the log before the reveal barrier.

Arcade has a dedicated introduction, three reels settling in sequence, and a
prize screen. Winnings start appearing in the HUD only after the final reel
settles at 2.2 seconds. Reduced motion uses static unknown faces until each reel
is revealed. Switch shows the wider board and slides tiles and their occupants
together over 1.2 seconds, without walking or jumping between their old and new
positions. These transitions use existing render frames and fixed geometry;
they do not regenerate board textures on each animation frame.

The HUD now includes the match target and a separate bank-to-win badge once a
solvent player reaches it. Status receipts identify Boon/BOOM commissions,
closed shops, reopening, and expiry rather than displaying a generic board
update. Results show the winner and asset breakdown, permit final-board
inspection, and survive the normal server shutdown and browser reload.

Validation used a frozen production build and real local servers. A fresh
Trodain match at target 1,500 finished in 26 player turns (4m33s), with Player 1
winning at the bank at net worth 1,824 while Player 3 held 1,849. All 194 recorded
presentation beats entered, became readable, exited, and completed in order,
with zero overlaps and zero browser exceptions. Focused browser fixtures covered
all five card reveals, Arcade, Switch, Boon, closure, bankruptcy results, bank
victory, reload/inspection/leave, and 1280×720 and 1600×1000 layouts.
An eight-second 1600×1000 frame sample during Arcade held 480 frames, median
16.7 ms, p95 16.8 ms, and zero frames above 50 ms. This is a local measurement,
not a guarantee for every device. Reduced-motion Arcade and a 2D card turn were
checked separately. The latter exposed and fixed a pre-existing readiness
reset: the SVG renderer must signal readiness when the joined state arrives,
not only when the renderer component first mounts.

Replaying the original forced-auction fixture now opens the 190-value shop at
190 and sells it to Player 3 for 192, rather than 3. The automated gates pass:
777 Python tests, 114 TypeScript tests, three server-rendered React tests, Ruff,
TypeScript checking, and the production build. The previous implementation
remains available at commit `7f24320` on the same experimental branch.


## Shared-browser presentation polish

Square picking keeps its world-space cursor on the board plane at the viewport
center. Keyboard motion and relative pointer motion move the raw world position;
nearby shops magnetize its displayed position. The camera translates with that
displayed point, preserving its pitch and distance, then restores the preceding
view when selection ends. Occupied shop plaques keep their full footprint.
Suit tokens are centered and enlarged when unoccupied, and move aside at a
smaller size when the active piece occupies that square.

Menu options use dark neutral surfaces; gold indicates the selected, focused,
or hovered option. Feedback is excluded from keyboard navigation and Tab order,
and requires a pointer click. Its modal remains keyboard-operable after opening.

Rolling has two distinct server barriers. The existing Roll action enters
`dice_spinning`, which carries no result value. The modal scopes Space and Enter to its Throw button. The human's Throw confirmation
releases `dice_rolled`; the authoritative result is then animated and read before
movement. AI owners acknowledge automatically, with the render driver retaining
the spin/read delays. The terminal also offers Enter/Space to throw.

`playback_settings` describes the human seats controlled by a connection and
whether every human seat shares it. That condition, rather than localhost or
human count, gates playback speed. In a local match each tap of Tab toggles
1× and 2×. Holding the key keeps the selected speed. Shift+Tab remains
available for focus navigation, and Tab retains its usual behavior in text
editing, reporting and developer tools. A browser may explicitly claim all
remaining human seats only if no other connection owns one. Response ownership
tracks the current prompt while presentation readiness retains the registered
connection identity. A second human connection disables accelerated playback;
AI strategy, money, RNG, and network timeouts do not change. `playback.ts` supplies
a continuous scaled animation clock so changing speed does not rewind movement.

Stock trading uses district selection followed by quantity entry. The same table
persists across both steps: player-colored columns and portraits, a highlighted
district row, a price column, and shop metrics beneath it. The quantity step
shows the transaction and cash consequences; Back returns to districts. Stocks
in the finance header means market value, consistent with the Wii reference at
41:04–41:05. The board camera widens and rises while this screen is open.

SVG texture replacement keeps the previous GPU map alive until its replacement
material commits, rather than disposing it as soon as ownership starts an
asynchronous image load. Roof and awning material identity follows map identity.


Validation for this pass: the production build was rendered at 1600×1000 and
1280×720, including district/quantity navigation and a verified three-share sale.
A four-human fixture exercised all seats from one browser, pointer-only feedback,
keyboard and pointer selection, and a yellow-player purchase with both occupied
and full-size house views. The selection's projected center stayed fixed (the
perspective bracket bounding box was 3.4px below the exact world-plane center).
Production dice result-to-movement times measured 2615ms at 1×, 1773ms at 1.5×,
and 1317ms at 2×. Each four-second spinning sample rendered 241 frames, with
median 16.7ms and p95 at most 16.8ms. These are local measurements, not a guarantee
for other devices. Evidence remains in the ignored `.runtime/reviews/polish/`.

### District shop expansion

The browser uses an ordered presentation sequence after buying or receiving
enough shops to increase the player's ownership in a district. A landed
purchase announces the new shop count. A complete district gets its own
domination notice, followed by a wider oblique overview with shop highlights
and hidden board characters. Every affected shop gets a camera stop in board
order. The normal purchase state and status totals are applied immediately.
The shop signs and native models read the prior shop price until their
individual stops, including the acquired shop's standalone price. The
shop-price increase and resulting maximum capital come from the server.
Unowned shops and other players' shops have no camera stops.

Each camera stop settles before it reveals the new sign and building tier.
The board stays lit behind the silver message frame. A short lift, gold ring,
and sparks mark the price reveal. The owner advances each notice with the Wii
confirm control, Enter, or Space. Observers follow the same server stages and
AI stages run automatically. A separate return stage restores the pre-tour
camera before the next gameplay input. The 2D renderer pans to the same
squares and updates the same sign values.

The [Wii reference's negotiated second and third acquisitions](https://www.youtube.com/watch?v=X2qSb8pwSMM&t=174s)
show the stage-by-stage shop prices. The [landed fourth acquisition](https://www.youtube.com/watch?v=X2qSb8pwSMM&t=199s)
shows the count notice, domination notice, overview, and four stops. In that
sequence the acquired Bakery is the third stop in board order.
