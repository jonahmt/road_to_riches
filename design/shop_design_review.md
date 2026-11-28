# Local shop design review

The shop presentation review is an isolated, loopback-only tool. It compares approved
review candidates without changing game rules. The built review and playable game are
served by one process so both read the same authoritative selection.

Build the web client, then run:

```bash
python3 tools/design_review_server.py \
  --static-root web/dist \
  --canonical-repo /Users/jonahtharakan/Desktop/personal_projects/road_to_riches
```

The review is at `http://127.0.0.1:15227/review/` and the playable route is at
`http://127.0.0.1:15227/game/`. The process refuses non-loopback binds. Selection data
is atomically stored in `.runtime/design-review/selection.json` and remains authoritative
after a restart. Browser storage is not an authority.

Curated comparison captures remain local and ignored under
`.runtime/design-review/reference-media`. The server exposes only the semantic allowlist
`/reference/{turn-menu,purchase,settled,rent,shop-art,currency}.png`; every other name is
404 and no filesystem path is accepted. A clean clone works without these optional files:
the review UI must show its unavailable state until the user supplies local comparison
media. Original captures are never copied into the build or committed.

When `--local-trodain-root` is supplied, `GET /api/design-review/v1/environment`
reports `original-wii` and the badge `Original Wii board · project shop and UI`. Only
the eight exact style/stage PNG names under `/review-captures-private/` are served from
the ignored `--private-capture-root`; every other filename is 404. Without the local
Trodain opt-in, the environment remains `project`, its private base URL is null, and all
private capture requests are 404. Clean clones therefore keep the portable project
backdrop and bundled project-only thumbnails.

## Version 1 contract

All endpoints are relative to `/api/design-review/v1` and use JSON. `GET /catalog`
publishes the valid scene, stage, UI-style, artwork, and feedback-status identifiers.
`GET /selection` returns the current revision and picks. `PUT /selection` requires the
last observed `expectedRevision`; stale updates return HTTP 409 with the current state.
`selectedVariant` is always derived from `picks.uiStyle`, so contradictory values cannot
be persisted.

`GET /feedback` accepts bounded `scene`, `stage`, and `limit` filters. `POST /feedback`
accepts the shared scene/stage/style/artwork identifiers, optional normalized x/y pin,
and 1–2000 characters of text. A successful submission creates a canonical Beads task
with the unique `design-review` label using a shell-free argument vector and stores the
structured record and request ID in Beads metadata. Reads list those canonical issues and
reflect their `open`, `in_progress`, or `closed` status; there is no supplemental feedback
queue that could disagree with Beads.
After creation, the service runs `bd backup --force` and copies the issue and dependency
exports to the tracked `.beads` JSONL files, following the repository persistence protocol.
Tests inject an isolated issue sink and never create canonical issues.

The canonical identifiers for the initial review are scene `shop`; stages `turn-menu`,
`purchase`, `settled`, and `rent`; UI styles `merchant` and `midnight`; and artwork
`storefront` and `mark`. A null feedback stage records feedback about the whole style.
The TypeScript definitions and API base live in `web/src/designReviewContract.ts`.

The identifiers deliberately remain stable while their review names describe the two
production visual languages. `merchant` is **Merchant Brass**: dark translucent panes,
warm brass rules, and restrained merchant-sign details. `midnight` is
**Arcade Marquee**: cream ticket surfaces, navy linework, amber accents, and numbered
arcade glyphs. The review wall renders the real production components for all four stages;
its small samples and asset strip are not separate mock implementations. Both choices
retain the same board snapshot, actor, values, actions, and artwork selection so the
comparison is about presentation rather than different game state.
The two styles preserve the same migrated in-game element slots, order, and interaction
positions. Their difference is surface treatment, glyph language, and modeled shop—not
a rearrangement of the decision or financial information.
Those shared slots follow the migrated game composition: purchase keeps the question
and Yes/No decision at upper left, finance/roster/shop facts at upper right, the expanded
buyer HUD at lower right, and the minimap at lower left. Rent uses the top-centered
payment toast with the regular HUD. Settlement returns to the normal board, owned 3D
shop, and lower-right standings without adding a deed, receipt, or acquisition banner.
Both project styles use the same Trebuchet MS humanist stack: sentence-case labels at a
regular weight and sturdier lining tabular figures for cash, prices, and rent. This keeps
the family close to the readable Wii menu/HUD proportions without copying its font assets
or allowing either candidate to substitute an Impact/ultracondensed display face.

The two primary candidate panes are live `/review-scene` embeds, not raster mockups.
They run the production 3D Trodain board simultaneously (one context per candidate),
place each candidate's real shop model on the board, and retain orbit rotation and zoom
for inspecting geometry in its in-game camera context. The wall must not silently switch
these primary panes to the old 2D renderer; a WebGL failure may expose the game's explicit
fallback. Four compact stage previews per style are release-QA captures of those same
production 3D scenes; selecting one switches both live panes to the corresponding stage.
They are evidence thumbnails, not remapped miniature layouts. The small asset strip uses
production glyphs plus a crop of the rendered 3D storefront and deliberately avoids the
retired photographed-board background. This keeps the default wall to two WebGL contexts
while the large panes remain interactive.

An optional private backdrop uses the migrated Trodain scenery, tile geometry, and
character roster around the two project storefront alternatives. Build that preview
with `VITE_GAME_ASSET_PACK=project VITE_LOCAL_TRODAIN_BACKDROP=1` and run the loopback
review server with `--local-trodain-root` pointing to the converted reference
worktree's `.runtime` directory. The dedicated route reads only supported 3D roles, four roster portraits, and the
shop-name table from that directory. The build contains no derived model files, and the project UI
pack remains selected. The normal distribution build uses the all-project backdrop.

**Proposed next evaluation sequence (not one of the four currently live screens):** begin
from real server balances with the player owning stock in a district, invest 999G in one
of that district's shops, and show the first payoff as the higher shop price immediately
lifting the value of those holdings. Keep the owned shop and its increased price visible
on the board through several naturally paced turns; when another player eventually lands
there, show the second payoff as that player paying the increased shop price. Review the
whole sequence with its full motion and sound, while keeping each decision, finance panel,
HUD, minimap, and payment in the established original UI slots.
