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
