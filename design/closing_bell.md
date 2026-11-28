# Closing Bell showcase

Closing Bell is an opt-in square type for Road to Riches. The local showcase
loads Castle Trodain into the existing game engine and replaces Take a Break
on square 23 with Closing Bell in memory. The original board file stays
available for normal play and for the control match.

## Launch and replay

Use the project Python environment and install the web dependencies as described
in [DEVELOPMENT.md](../DEVELOPMENT.md). From this worktree, build and launch:

```sh
VITE_GAME_ASSET_PACK=reference pnpm --dir web build
PYTHONPATH=src python -m tools.closing_bell
```

Open [Closing Bell](http://127.0.0.1:15237/). Open the
**Closing Bell** menu in the upper-right corner. **Replay opening** starts a
fresh match in the same mode. **Play original** starts the control match. Loading the
current match address again reconnects to that match. The launcher serves its
own frontend on port 15237 and owns one game process per mode on ports 19936
and 19937. Stopping the launcher also stops its game processes. The normal
**Tools → Save** action at the pre-roll prompt writes `latest.json` under
`.runtime/closing-bell/saves/mod/` or `.runtime/closing-bell/saves/original/`.
To continue that saved game using the standard launcher, pass its path to
`./play.sh --resume` from this worktree. Resumed games use normal random dice.

For the local Trodain graphics, use the reference asset pack and run the
[local extraction setup](experimental_3d.md#selectable-asset-packs) with your own
disc files before building. The reference provider reads the ignored `.runtime/`
Trodain, board scene, characters, game art, UI, UI native, models and materials
directories produced by the importer. Source for the new bell marker and tile
lives in the web client. Keep the extraction and reference build output local.
The `project` and `none` asset packs also build from the source checkout.

## Opening and control

The human starts with 1,200G, 99 shares in District D at 14G, and three of the
district's four shops, including Lens Shop (#5). Roll and confirm the stop on
Closing Bell. Select Lens Shop and invest 999G to see the shop upgrade, the stock
price increase and the nine bonus shares. The next rival lands on Lens Shop
and pays its new rent. The first two players each roll a fixed 1 on their first
turn, so the same sequence is available on every replay. All later rolls use
the game's normal dice.

The original control uses the same finances, properties and rival positions.
The human starts one step from their own Lens Shop so the first roll opens the
standard shop investment. Investing the same 999G makes the shop value, share
price, rent and dividend directly comparable. The original investment grants
no bonus shares.

## Investment screen reference

The Wii investment screenshot from the [GamePro screenshot gallery](https://www.gamepro.de/galerien/strassen_des_gluecks%2C94235.html)
guided the placement of the amount wheels, the shop card with before-and-after
values, the minimap, and the active player's asset card. The browser uses
imported fonts, rank art, and shop art with CSS wheel framing and explicit
pointer controls. Closing Bell adds a bonus line to the same screen. The
reference uses a different shop and save, so the comparison covers presentation
and the browser's projected amounts use the current match state.

## Use on another board

Copy a board JSON and change a compatible square's `type` to `CLOSING_BELL`,
keeping its ID, position and waypoints. Prefer a non-shop square and keep the
board's suit collection routes intact. Then start the copied board through the
normal game launcher. On a Trodain board adapted for the local reference art,
optionally set the tile's `custom_vars.presentation_base_type` to its original
type, such as `TAKE_A_BREAK`. This hint matches the tile's location to the source
scene while displaying the Closing Bell design. Landing on the bell gives the player an optional
investment in an eligible owned shop, capped at 999G, with one share in that
shop's district per full 100G invested. This board-authored use inherits
ordinary match startup and random rolls.
