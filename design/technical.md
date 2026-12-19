# 

# ---

# Road to Riches Technical Design

# Intro

This section describes technical design for the actual implementation of the road to riches game. It does not need to be followed exactly, but any deviation needs to be approved and documented. The designs in this section have had much thought put into them and are likely the most *scalable and flexible* way to implement things, even if not the easiest.

This section does not have a clear overarching structure and instead is a random list of how to handle specific parts of the game.

# Client-Server Model

The game **will** be implemented with a client server model. This cannot be changed. The server is the source of truth for the game state and all events and actions that occur. The client is simply the UI that players use to interact with the game. A server may connect to up to N clients, where N is the number of players. 

## P0.5 Local Playable and Backend Readiness

Before starting the web app client in earnest, the project should reach a
P0.5 stabilization milestone with both local-playability and backend-readiness
criteria:

* A complete game can be played end to end without any known or reproducible
  bug, including minor state, log, UI, or timing inconsistencies that would make
  the game confusing to review.
* Save and resume works between turns. Quitting in the middle of a turn is out
  of scope for this milestone.
* The backend event system remains scalable: each event type should fit the
  normal event pipeline, serialization, logging, and replay/debugging model
  without one-off control flow or fragile special cases.
* One server process can host multiple simultaneous games, and socket messages
  are routed to the correct game, connection, and player slot.
* A detailed append-only diagnostic log can be enabled for a game. This log is
  separate from the TUI presentation log and records enough event/input detail
  to review the complete game after the fact, including actions that were later
  undone in the UI.

For P0.5, "between turns" means the pre-roll decision point for the current
player. The TUI save action is only exposed from that pre-roll prompt; loading
the save reconstructs the board/state/config and the game loop re-enters the
same player's pre-roll prompt. Mid-turn saves do not serialize the pending
event queue and are deliberately out of scope until a broader save semantics
design is accepted.

New games choose the first player once during backend game initialization,
before the initial `TurnEvent` is enqueued. After that, turn order advances by
the normal player-index cycle. Save/resume does not reroll this choice; the
saved `current_player_index` is authoritative.

In socket/server play, saves are backend-owned. A client may send a `save_game`
request for its assigned player and session while that player is at the
pre-roll prompt, but the server writes the save from its authoritative
`GameLoop` state and session `GameConfig`. Clients must not persist socket-game
saves from local snapshots because they do not own the canonical board path,
player count, or runtime config.

Dev/debug event controls are development tooling, not normal gameplay. The
launcher `--debug` flag is the explicit switch for exposing TUI dev controls
and for allowing server-side `dev_event` execution. Client-created lobby games
inherit the server process debug setting; clients cannot enable dev events from
their `create_game` payload.

In-game issue reporting is separate development tooling. A normal single-game
server enables it by default for the local browser workflow; `--no-reporting`
disables it, while lobby servers default it off unless explicitly started with
`--reporting`. The setting belongs to the server process and cannot be enabled
by a client. A `submit_report` is accepted only from a socket already joined to
the addressed game and only when its `player_id` is currently owned by that
socket. The response is always a `report_result` containing success plus either
the new Beads issue ID or a retryable error.

The report payload contains a category (`bug`, `minor_fix`, or `suggestion`),
Beads priority 0-3, summary, description, and optional state/image fields.
State capture defaults off. Attachments are optional PNG, JPEG, or WebP files,
limited to 10 MiB decoded; the backend validates Base64, MIME/signature
agreement, and replaces the supplied name with a safe basename and
content-derived extension. The browser cannot choose an output path.

Beads remains the only issue tracker. Intake creates a real issue labeled
`in-game-report`, `auto-fix`, and its category, with structured metadata that
records the evidence path, report/session/player IDs, source commit, timestamp,
and state choice. Immutable supporting evidence lives under
`artifacts/in_game_reports/<uuid>/`: `report.json`, an optional
`game_state.json`, and an optional sanitized image. When selected, the state
file captures the authoritative serialized game state and runtime config,
session identity, active input/presentation request, movement dice, and the
latest 100 backend presentation-log lines. No mutable issue status is written
into this artifact directory.

Report persistence uses the ignored repository-local
`.beads/dolt-access.lock` for its short Beads mutation/export transaction. The
scheduled orchestrator uses a separate `.beads/report-orchestrator.lock` for
its longer whole-run lifecycle. Evidence is first written to a same-filesystem
temporary directory. Intake creates the issue with `bd create --json`, runs
`bd backup --force`, atomically refreshes tracked `issues.jsonl` and
`dependencies.jsonl`, and only then atomically exposes the final evidence
directory. A failure after issue creation deletes that just-created issue and
re-exports Beads as transaction rollback; the client receives failure and no
partial evidence directory remains. Filesystem/Beads work runs off the asyncio
event loop so report submission does not block unrelated socket traffic.

When `--report-repo PATH` is supplied to a server, persistence targets that
control checkout while the source commit is resolved from the checkout running
the server. This supports commit-pinned managed game worktrees without
misreporting the code version or writing mutable intake into the live runtime.

The diagnostic log is written as JSON Lines by the backend game loop when
enabled through runtime configuration. It is not saved inside normal save files
and should record backend events, player input results, presentation messages,
and log retractions without deleting or rewriting earlier entries.

Semantic presentation milestones that must finish before gameplay continues use
serializable `PresentationBarrierEvent` checkpoints in the normal event
pipeline. The server sends a uniquely identified `presentation_request` owned
by one player and blocks until the socket currently assigned to that player
sends the matching `presentation_ack`. Other clients may render the presentation
as read-only observers, but cannot release it. AI clients acknowledge their own
presentations after their normal configured response delay. The active barrier
is replayed during reconnect/state synchronization, and stale, duplicate,
wrong-player, or wrong-socket acknowledgments are ignored. Request and
acknowledgment records belong in the append-only diagnostic log.

Presentation requests contain semantic game facts only. The backend does not
send animation durations or client timing instructions; each client owns how it
renders the checkpoint. Routine movement, logs, and minor feedback remain
non-blocking, while fire-and-forget `ui_notification` messages remain available
only for presentation metadata that is explicitly not a gameplay barrier.

Successful opponent-shop rent payments create a `rent_payment` presentation
barrier immediately after `PayRentEvent` mutates the authoritative state and
before forced-buyout decisions or later queued gameplay can proceed. The payer
owns the acknowledgment. Its semantic payload contains payer, shop owner,
square, district, final rent, dividend payouts, and commission payouts; clients
must not recalculate those values. Closed shops and other zero-rent outcomes do
not open the barrier. AI payers release it using the configured presentation
delay, while human payers explicitly continue it.

The Trodain launcher enables `RTR_TRODAIN_SHOP_PRESENTATIONS=1` for the
default single-human session. A shop purchase or forced buyout creates one
`shop_purchase` barrier owned by the buyer before stock price presentations.
The server reports `owned_count` and `district_total` independently of the
number of tour stops. It lists the buyer's existing shops in square ID order
if rent or remaining investment capacity increased, then the purchased shop.
Each stop provides `old_price`, `new_price`, `old_max_capital`
and `new_max_capital`. The purchased shop uses standalone ownership as its
baseline. Other shops use the previous district count. Calculations retain
investments and apply rent modifiers, including closures.

For a human buyer the client acknowledges a single stop after 850 ms. A tour
waits for confirmation on the district banner and each stop, sending only one
acknowledgment at the end. For an AI buyer the client automatically advances
after `intro_ms` (1,650 ms) then every `stop_ms` (2,550 ms). A single shop
has no intro and uses 850 ms. The buying AI acknowledges after
`intro_ms + len(shops) * stop_ms`. The human viewer sends no acknowledgment.
Other sessions retain their existing event order and pacing.

The same Trodain flag enables two receipts after successful mutations and
before the associated price presentations. Neither changes an input payload.

- `stock_trade` carries `player_id`, `district_id`, `side`, actual filled
  `quantity`, `unit_price`, `total`, `shares_after` and `cash_after`. Human
  traders acknowledge the receipt explicitly. AI traders use the configured
  presentation delay with a two-second minimum during courtyard playback.
  A partial liquidation can lead to another liquidation
  request. Hide the previous menu while its response is pending.
- `shop_investment` carries `player_id`, `square_id`, actual invested `amount`
  and before/after pairs for `value`, `price` (rent) and `max_capital`.
  The server reconstructs the old value using the applied amount and
  computes both rents with the same status modifiers. The client shows the
  value change for `intro_ms` and rent and remaining capital for `stop_ms`
  (2,000 game milliseconds each). The local human client acknowledges
  automatically after both messages. AI timing uses their sum on the server.

The event pipeline snapshots current stock prices immediately around every
event execution and records only authoritative before/after changes on that
event. Pending buy/sell fluctuation is deliberately excluded because it is not
part of `current_price`; the change is detected later when the end-turn
`StockFluctuationEvent` applies it. The game loop turns each recorded district
delta into a sequential `stock_price_changed` presentation barrier owned by the
event's player (or the current player when an event has no explicit owner).
Payload facts include district, old/new price, delta, cause event, and every
player's post-event quantity and resulting holding-value change. This same path
therefore covers immediate investment/property/event changes and deferred
buy/sell changes without maintaining a second list of price-changing event
types.

### P0.5 Readiness Evidence

As of 2026-07-02, backend readiness is tracked by Bead
`road_to_riches-fruo`. The automated acceptance baseline is:

* Full suite: `venv/bin/python -m pytest` reports 657 passed.
* Style gate: `venv/bin/python -m ruff check src tests tools cards scripts`
  reports no findings.
* End-to-end automated confidence: `tests/test_headless_soak.py` runs
  multi-turn AI soak games, completes a converted Trodain game to game over,
  and completes a socket server plus in-process AI game to game over.
* Networked TUI confidence: `tests/test_tui_network_smoke.py` drives a
  Textual `GameApp` client against a real `GameServer` over WebSockets with
  in-process AI peers, starts from a resumed backend state, triggers a
  backend-owned pre-roll save through the TUI bridge, loads that save artifact,
  submits a human-slot response through the TUI, and observes game-over delivery
  to the TUI and all AI clients.
* Save/resume coverage: `tests/test_save.py`, `tests/test_main_cli.py`,
  `tests/test_game_loop.py`, `tests/test_client_bridge.py`,
  `tests/test_server_input.py`, and `tests/test_server.py` cover local resume,
  pre-roll re-entry, client save requests, matching pre-roll authorization, and
  backend-owned socket saves from authoritative session config.
* Event-system coverage: `tests/test_pipeline.py`, `tests/test_game_events.py`,
  `tests/test_turn_events.py`, `tests/test_game_loop_scripts.py`, and venture
  deck/serialization tests cover the event pipeline, event serialization,
  script-driven follow-up events, logging, and replay/debugging foundations.
* Multi-game server coverage: `tests/test_server_session.py` and
  `tests/test_server.py` cover session lookup, default-session compatibility,
  `create_game`, `join_game`, `list_games`, host force-start, private/public
  discovery, invalid-board rejection, `game_id` routing, and sync access checks.
* Diagnostic logging coverage: `tests/test_game_loop.py` records append-only
  JSONL messages, events, inputs, and log retractions.

The P0.5 readiness gate is considered satisfied when the automated acceptance
baseline above passes in the current worktree and the tracking Beads
`road_to_riches-fruo` and `road_to_riches-pdl6` are closed with the observed
test evidence. A later manual exploratory TUI pass may still be useful, but it
is no longer a blocking requirement for beginning web-client development.

`PASS_PLAYER_ACTION` is not required for P0.5 web-client readiness. It remains
future event-system surface area for player/NPC/cameo pass interactions and is
tracked outside the readiness gate by `road_to_riches-72s`.

## Benefits of this design:

* Easy to switch to add support for (P3) online play  
* Easy to develop multiple clients in different styles while only having one server codebase.  
* Prevents cheating as the server validates the state and actions taken at each step.   
* If playing locally, the client and server can easily run as separate processes on the same machine

## Tradeoffs

* Some logic has to be implemented twice  
* Syncing game state between players needs to be continuous, so other players can see what another is thinking, not just the result at the end of their turn

# Library/Binary Model

* Most code (pretty much all code) should be implemented as library code. Library files should also have unit tests to verify correctness. 
* Main files will only be a very thin wrapper around the main library code.

# Game State

The state of the game is relatively easy to represent. It has these components:

* Current player id  
* Board state  
  * Current board layout (all square types, locations, and waypoints)  
  * Alt board layouts (when switches are pressed)  
  * Board metadata  
    * Venture cards available  
    * Max dice roll, promotion info, etc  
  * Property owners  
  * Property values  
  * Property and district statuses  
* Stock state  
  * Stock prices  
* Player state  
  * Player positions (id of squares) and directions (id of a “from” square)  
  * Player levels  
  * Player ready cash  
  * Player stock ownership  
  * Player statuses  
* Event Queue, History, and Rewind stack  
  * The event queue represents the current, actual event that is taking place and what needs to follow.   
  * History contains all events that took place from the start of the game. It can be used for replays and analysis. Doesn’t need to be sent to each client every turn.   
  * Rewind stack contains events that are undoable. Pretty much this is only movement actions before the player confirms the square they will land on.

# Event Queue

Events in the game will be managed by a central queue. Each turn, the player starts with a basic “TURN” event in the queue, and it gets added to from there. The benefit of this approach is that it’s simple to debug and develop, supports a history and undoing action by rewinding the queue, and makes AI agents easy to add as they can simulate the event queue to decide what actions are best. Whenever an event is popped off, it is sent to the clients so they can update the UI including playing any animations. Sometimes the client may work ahead for example in the case of player movement. But internally it will always stay synced with the server. 

All boards will have the basic player events, where they get a “TURN(player id)” added at the start of their turn. Some boards will add board specific events if for example something needs to happen every other turn. (P2) Also, cameo characters are easy to add as they just get added into the queue like a normal player, such as “CAMEO\_TURN(cameo\_id)”.

The game loop routes executed events through one structural pattern-match in
`GameLoop._dispatch`. Cases are grouped by lifecycle events, interactive init
events, and leaf events that create presentation barriers. Unmatched leaf
events deliberately fall through to the shared logging and stock-price
presentation paths. Keeping this router declarative makes event additions easy
to audit while preserving each concrete event class as the owner of state
mutation and serialization.

## Sample Turn

Here is a sample turn, and the event queue that will populate and contract. This showcases the server side of things, throughout, the non-current player clients will have the events broadcast to them from the server so they can follow along. Let the player id be 0\.

Turn starts  
\[TURN(0)\]

TURN(0) is popped from the queue and handled by the system. It represents the start of the player’s turn, and they can choose any actions to take. It first sets the state.curr\_player\_id to 0\.

Player selects sell stock  
\[INIT\_SELL\_STOCK(0), TURN(0)\]

Since selling stock is a pre dice roll action and can be done unlimited times, TURN(0) is readded to the end of the queue (after the sell stock option) so the player can take additional actions.

INIT\_SELL\_STOCK(0) is popped off the queue. It represents player 0 selling stock. The server will hold this event until the player client sends a valid stock selling response (request?). In this case, lets say the player chooses to sell 10 stock in district C. Therefore their response is something like (just hypothetically)  
{  
sell\_stock {  
  player\_id: 0,  
  district\_id: 2, // C  
  quantity: 10,  
}  
}

The server verifies that this is valid by checking that player 0 does indeed have at least 10 stocks in district C. It then adds the appropriate event to the event queue, which is handling the stock selling response

\[SELL\_STOCK(0, 2, 10), TURN(0)\]

The SELL\_STOCK(0,2,10) represents the stock selling action. It cannot be undone after it’s processed. The server updates its internal state by lowering player 0’s stock in C by 10 and increasing their ready cash by the corresponding amount. Then since \>=10 stocks in a single district were sold, that stock price lowers following the formula in Gameplay Spec.

\[TURN(0)\]

Player 0 now takes another action. Let’s say they choose to try and trade one of their shops with one of player 3’s shops.

\[INIT\_TRADE\_SHOP(0), TURN(0)\]

Again, the TURN(0) is added because the player can take additional actions after trying (or succeeding) to trade shops. INIT\_TRADE\_SHOP(0) represents that 0 will start a shop trade. The server will wait for the trade response. Let’s say player 0 is offering two of their shops (ids 10, 11\) for one of player 3’s shops (id 20\) and 500G. Then the response looks something like  
{  
propsed\_trade {  
  sender: 0,  
  recipient: 3,  
  sender\_shops: \[10, 11\],  
  sender\_gold: 0,  
  recipient\_shops: \[20\],  
  recipient\_gold: 500,  
}  
}

The server verifies that this is a possible trade, and adds it to the queue:

\[PROPOSED\_TRADE\_SHOP(0, 3, \[10, 11\], 0, \[20\], 500), TURN(0)\]

PROPOSED\_TRADE\_SHOP(...) is popped off. It represents player 3’s option to accept or modify the trade. The server sends the info to player 3 and waits for a response. Let’s say player 3 thinks 500G is too much but would be willing to do it for 200G. Note that player 3 is only allowed to accept, cancel, or modify the gold. They cannot change the shops involved. Their response would be a proposed\_trade object:  
{  
propsed\_trade {  
  sender: 3,  
  recipient: 0,  
  sender\_shops: \[20\],  
  sender\_gold: 200,  
  recipient\_shops: \[10, 11\],  
  recipient\_gold: 0,  
}  
}

Note that the sender and receiver have flipped, as if the trade was initiated by player 3\. But on their client, 3 would only have the options accept, reject, and change gold. Now this new proposed trade is added to the queue:

\[PROPOSED\_TRADE\_SHOP(3, 0, \[20\], 200, \[10, 11\], 0), TURN(0)\]

So the proposed trade is popped off and sent to player 0\. Let’s say they accept the trade:  
{  
accepted\_gold {  
  sender: 0,  
  recipient: 3,  
  sender\_shops: \[10, 11\],  
  sender\_gold: 0,  
  recipient\_shops: \[20\],  
  recipient\_gold: 200,  
}  
}

The sender and recipient have flipped back. Basically, the sender will be the player who is taking action on the trade. Now, the event queue contains the accepted trade.

\[TRADE\_SHOP(0, 3, \[10, 11\], 0, \[20\], 500), TURN(0)\]

The server pops off TRADE\_SHOP(...) and updates the game state accordingly. Then, the queue is just TURN(0) which gets popped off, allowing player 0 to input more actions. Let’s say they finally decide to roll the dice:

\[ROLL(0)\]

Note that TURN(0) is finally removed from the queue, since after rolling player 0 will not be able to take any more actions (voluntarily). At this point the server pops off the ROLL(0). The server generates a random number from 1-max roll (usually 6). It sends an authoritative `dice` message marked as a newly animated movement roll; the client animation must land on that server result. Later messages that update the remaining movement are marked as static updates and do not replay the roll. Scripted `ROLL_FOR_EVENT` results use the same message with event purpose, so clients can reveal the result temporarily without treating it as movement state. A MOVE event is added to the queue representing that the player is now moving on the board. Let’s say the player rolls a 4\.

\[WILL\_MOVE(0, 4, 4)\]

Note that the WILL\_MOVE operation has 3 parameters: the player id, the total roll, and the number of squares left. The total roll is needed because the player can go backwards to undo a turn before finally stopping and committing to a path/final square. But to go backwards, we need to remember the starting square of the player, which we will do via the total roll. If total roll \= squares left, they cannot continue backwards. The server pops off the WILL\_MOVE which represents waiting for the player input. The player's response should be a valid square based on their “from” square and the waypoints of the current square. Let’s say they move from square 60 to square 61:  
{  
player\_move: {  
  from: 60  
  to: 61  
}  
}

Now, the server will add these events to the queue:

\[MOVE(0, 60, 61), PASS\_SQUARE\_ACTION(0, 61), WILL\_MOVE(0, 4, 3)\]

MOVE represents the player movement. The server pops it off and updates the player position. PASS\_SQUARE\_ACTION(0, 61\) represents the player passing square 61\. If the square has a pass action, it will add those events to the queue when popped off. Otherwise, it will get popped off and do nothing. In this case, let’s say square 61 was a normal square so nothing happens. If a player (or npc/cameo) had been on square 61, we would also add a PASS\_PLAYER\_ACTION(0, p\_id), which could have a variety of effects depending on the player statuses or what npc is passed. WILL\_MOVE(0, 4, 3\) is the next opportunity for the player. When the server pops it off, it again represents waiting for player input. Let’s say the player moves to square 62\.

\[MOVE(0, 61, 62), PASS\_ACTION(0, 62), WILL\_MOVE(0, 4, 2)\]

Square 62 was actually a checkpoint owned by player 1, which does have a pass action. Therefore, it resolves and is added to the event queue:

\[PAY\_RENT\_CKPT(0, 1, 62), WILL\_MOVE(0, 4, 2)\]

PAY\_RENT\_CKPT event is then popped off and resolved, which means the checkpoints current toll is paid from player 0 to player 1\. Vacant plots usually have special rent functions, which is why it uses PAY\_RENT\_CKPT instead of PAY\_RENT. (Though in the implementation, these may end up being the same it’s best to keep them separate for now). 

\[WILL\_MOVE(0, 4, 2)\]

Now, let’s say the player decides to undo the previous move, which is a valid option from this state as 4 \!= 2\.   
{  
player\_undo\_move: {  
  from: 61  
  to: 62   
}  
}

Every change to the game state should be saved in a log until an undoable move is reached. So in this case, we would have saved the previous state before the move and can directly roll back to that. State also includes the event queue, so that comes back for free:

\[MOVE(0, 61, 62), PASS\_ACTION(0, 62), WILL\_MOVE(0, 4, 2)\]

There are no special UNDO actions because there should never be a difference in game state vs if the move/undo never happened. The MOVE action and subsequent events are simply rolled back. 

Now the player moves to square 70 instead (from 61, this is a valid choice because boards have branching paths). The player finishes their turn in a similar manner until they run out of moves. The queue will look like

\[WILL\_MOVE(0, 4, 0)\]

When the server pops this event, the only valid responses are undo move and stop. Let’s say the player confirms that they want to stop on this square (72), which is a commitment:  
{  
player\_stop: {  
  on: 72  
}  
}

Now, the server adds the stop action to the queue. At the same time, the end of player 0’s turn and the start of the next player’s turn is added to prepare. 

\[STOP\_ACTION(0, 72), END\_TURN(0), TURN(1)\]

The STOP\_ACTION resolves by adding the square’s stop events to the queue. Let’s say this is a take a break square. It has a more complex event script, which will be written in python

\`\`\`  
shops \= \[square.id for square in state.board\_state.squares if square.is\_property() and square.owner \== state.curr\_player\_id\]  
state.event\_queue.appendleft(ADD\_STATUS\_TO\_ALL\_SHOPS(shops, CLOSED, 1));   
\`\`\`  
(not exactly, details like event syntax needs to be refined)

This adds the ADD\_STATUS\_TO\_ALL\_SHOPS event to the queue. Note that the current\_player.all\_shops() did not add an event to the queue, as it is a read only function that doesn’t require any animation to play. While executing the script the server will just replace this with the result 

\[ADD\_STATUS\_TO\_ALL\_SHOPS(\[...\], CLOSED, 1), END\_TURN(0), TURN(1)\]

The ADD\_STATUS\_TO\_ALL\_SHOPS event is popped off. The first parameter is a list of shops. In this case, it is a list of all the shop ids owned by player 0\. The second param is the status to add. The third parameter says how many turns to apply the status for. In this case it’s just a single turn. The shops close, and then END\_TURN(0) is popped off. This is read by the server which then analyzes the board state to add a variety of events. First, it would check if player 0’s ready cash is negative. In this case, it isn’t so nothing happens there (if it was, remember they are forced to sell assets. A corresponding event would have been added). Then, it checks to see if any stock prices need to update. In this case, since at the start of their turn player 0 sold 10 stock in district C, it does. The event is added:

\[STOCK\_BUY\_SELL\_ADJUSTMENT(2, \-10), TURN(1)\]

The parameters are the district and the number of stock that was added/sold (negative for sold). The server will pop it off and calculate the necessary change (technically this would have also been calculated earlier and displayed WHILE the player was choosing how much stock to sell. but it doesn’t take effect until this point, and it might as well be recalculated here, i.e. the computation doesn’t need to be saved). The change is applied to the game state.

At this point, if the board has any scheduled events, they would be added to the queue as well. In this case, there are none, so now it’s finally player 1’s turn.

## Event Scripts

More complex events such as the CLOSE\_ALL\_SHOPS event will be implemented as python scripts. Specifically they are generator functions. Any events that the script wants to execute should be in the form of a yielded event. Reads can be done directly, or in the form of a yielded event with a set value if an animation needs to play. The value required will be added by the caller as the return value of the yield (python magic). A requirement for this to work is that all Events should implement a get\_result function that returns the result that should be added back to the script execution. It only needs to function AFTER the event executed. For Events not designed to return values, they can just return None which can be added as the default behavior (or even better throw some exception like UnimplementedError python equivalent).

An event script is added as SCRIPT(“event.py”), where “event.py” is of course replaced with the path to the script. It resolves by reading and executing the generator function. Anytime the generator yields an event, the yielded event is added to the event queue. Additionally, the ScriptEvent that was in the middle of execution also re-adds itself to the event queue, so when the yielded event finishes it can continue. 

As a proof of concept, here are some of the sample venture cards from Gameplay Spec and the scripts they could be implemented as (WIP, ideally will add helper functions and such to simplify some of this logic. Also, need to figure out event syntax).

* You can choose which way to go next turn\!

\`\`\`  
state.player\_state\[state.curr\_player\_id\].from \= None \# None allows player to move any direction on their turn  
\`\`\`

* Roll the dice again\!

\`\`\`  
yield ROLL(state.curr\_player\_id) \# might need to also remove the END\_TURN that was already in the queue, or make sure this roll doesn’t add another one at least  
\`\`\`

* All your shop prices increase by 30% for one turn\!

\`\`\`  
shops \=  \[square.id for square in state.board\_state.squares if square.is\_property() and square.owner \== state.curr\_player\_id\]  
yield ADD\_STATUS\_TO\_ALL\_SHOPS(shops, PRICE(30), 1));   
\`\`\`

* You can invest in one of your shops\!

\`\`\`  
yield INVEST\_IN\_SHOP(state.curr\_player\_id))  
\`\`\`

* Roll the die and get 11x the number rolled from each player\!

\`\`\`  
roll \= yield ROLL\_FOR\_EVENT(state.curr\_player\_id)) \# ROLL\_FOR\_EVENT generates a random number, plays the roll animation, and sets the input to the result. It is NOT a roll for movement.  
amount \= 11 \* roll  
stolen \= 0  
transaction\_dict \= {}  
for p in len(state.player\_state):  
  if (p \!= state.curr\_player\_id and state.player\_state\[p\].is\_player()) and state.player\_state\[p\].net\_worth() \> 0:  
    transaction\_dict\[p\] \= \-amount  
    stolen \+= amount  
transaction\_dict\[state.curr\_player\_id\] \= stolen  
yield TRANSACTION(transaction\_dict) \# TRANSACTION takes an arbitrary transaction dict and applies it to each player simultaneously. Extremely useful for all sorts of events.  
\`\`\`

* You’re forced to sell a shop to the bank for only 200g more than its value

\`\`\`  
shops \= \[square.id for square in state.board\_state.squares if square.is\_property() and square.owner \== state.curr\_player\_id\]  
shop \= yield PLAYER\_CHOOSE\_SHOP(state.curr\_player\_id, shops)  
yield SELL\_SHOP\_WITH\_MOD(shop, lambda x: x \+ 200\) \# Sells the shop but the owner receives the functional parameter evaluated on the shop value, instead of the actual shop value.  
\`\`\`

* Optionally pay 100g to warp to the bank

\`\`\`  
if state.player\_state\[state.curr\_player\_id\].ready\_cash \< 100:  
  yield MESSAGE(“Sorry, you don’t have enough ready cash to cover the cost\!”) \# Simply displays a message to the player  
  return  
choices \= {}  
choices\[“Warp\! (100G)”\] \= True  
choices\[“Stay here” \= False  
choice \= yield MESSAGE\_WITH\_DECISION(“Warp to bank?”, choices) \# Displays messages, and options from choices. Returns with the value of the selected choice  
if choice:  
  yield TRANSACTION({state.current\_player\_id, \-100})  
  yield WARP(state.current\_player\_id, 0\) \# Bank always has id 0 \- probably should use a variable though instead of a magic number  
\`\`\`

The script will be wrapped in a ScriptRunner object that runs the yielded events and continues execution until the script reaches a StopIteration exception (returns).

# Execution Flow

This section describes how each component starts up, plays the game, and shuts down. Note that for P0,1,2 only local play needs to be supported (i.e. the server and clients are just different processes running on the same machine. Network play is P3. However, the architecture should still be built with eventual network play in mind to make that transition as seamless as possible. Therefore WebSocket must be the standard communication method between clients and servers, from the very beginning. 

The server should log all events it executes. Not in full json format, but an abbreviated string version. 

## Start Up

### Current P0/P0.5 Implementation

The current implementation intentionally uses a **single-session server** for local playable development. A server process is launched with a resolved board path, human count, AI count, and options; it owns exactly one `GameLoop`. Human clients are assigned player IDs as they connect, AI clients are spawned by the server, and the game starts once all configured player slots are connected. The legacy `start_game` protocol message is accepted only for compatibility and does not currently create or configure games.

This is a development simplification, not the final online architecture. Before P3 online/multi-game support, introduce a session manager that owns game IDs, host configuration, join/discovery behavior, and routing between connections and game instances.

The first session-routing step keeps the current local launcher behavior as a
default session while introducing `game_id` as the stable routing envelope.
Messages without `game_id` are routed to the default session for backward
compatibility. Session-aware clients should treat `assign_player.game_id` as
the authoritative game session and echo it on input, identify, and debug
messages. Server-to-client gameplay messages may include `game_id` so one
connection can eventually distinguish updates from multiple games.

The dynamic session lifecycle is socket-driven: a lobby-mode server starts
without a default game, accepts `create_game` messages with board/human/AI
configuration, returns a generated `game_id`, assigns the host to player slot
0, and lets later clients `join_game` by that `game_id`. Each session owns its
own `WebSocketPlayerInput`, readiness state, AI process list, and game thread;
once all human and AI player slots are connected, that session starts
independently of other sessions. The local launcher still uses the default
session path for compatibility.

Player-slot ownership is exclusive even when an older browser socket remains
open. A forced claim transfers the slot authoritatively, unbinds the previous
socket, and closes that socket with application close code `4001` plus a
human-readable replacement reason. If an unbound or wrong-owner socket races
an `input_response` after that transfer, the server returns `input_rejected`
instead of silently dropping the response; ownership loss also closes the
socket with code `4001`. Other rejected responses keep the connection open and
are followed by the current authoritative snapshot so a legitimate client can
recover its active prompt.

Each registered WebSocket has a strictly ordered outbound sender with a hard
limit of 128 reserved or queued messages. The reservation is made before a
game-thread send is handed to the asyncio loop, so the loop's thread-safe
callback queue cannot become an unbounded second buffer. If a connection
exceeds the limit, the server discards that connection's stale backlog and
closes only that socket with application code `4002`; the game and other
clients continue normally. The client surfaces a reconnect instruction, and a
reconnected player receives the authoritative state plus any active movement dice,
input request, and presentation barrier instead of replaying the discarded
backlog. The reconnect dice message is static so it restores the current face
and remaining movement without replaying an animation; temporary event dice are
not persisted in this snapshot.

Successful suit collection is also surfaced as an ephemeral `suit_collected`
UI notification after the authoritative state refresh. Its payload identifies
the player, collected suit, and current square so graphical clients can connect
the board source to the HUD destination. Standard-suit duplicates emit nothing,
while every wild-suit increment emits once. The notification is presentation
state only and is intentionally absent from reconnect snapshots.

Hosted games expose ordinary AI response pacing through `--ai-delay`. The
default is 0.3375 seconds per AI response, including each path-selection step.
This is 35% longer than the earlier 0.25-second pacing. Presentation barriers
use a separate `--ai-presentation-delay`, now 1.35 seconds by default—also 35%
longer than its earlier 1-second value—before the owning AI acknowledges and
releases the barrier. Launchers and server/session fallbacks share both
defaults, while explicit flags or the `ai_delay` and `ai_presentation_delay`
lobby session values can override them independently.

The local single-human courtyard browser sends `enable_playback` after
each `assign_player`. The server accepts this only from the socket controlling
player 0 in the default server-paced game. This connection can acknowledge
two automatic presentations. Both use the existing `presentation_request`,
`presentation_ack` and `presentation_resolved` messages. Player 0 owns the
acknowledgment while the payload identifies the acting player.

- After accepting an AI response, the server closes the input prompt and
  sends `ai_decision` with the original `request` (type, player_id, data)
  and the actual `response`, including a declined choice. The game thread
  waits for the browser to finish showing the choice before returning it
  to the engine. This replaces the fixed AI response delay. Existing
  validation, transaction, and stock price presentations follow in order.
- A script that yields `RollForEventEvent` uses the normal event pipeline.
  Dispatch presents `event_roll` with the roller's `player_id` and the
  single server-generated `value`. The browser animates the throw
  automatically. The generator receives its result only after that
  presentation, so a payout or a further decision cannot preempt the roll.
  The movement counter remains separate.

The server sends these two presentations only to the opted-in browser.
Disconnecting or replacing that socket releases automatic playback and
clears the opt-in. A 30-second timeout guards against an unresponsive
renderer. Normal input and result barriers keep their own reconnect
behavior. Other clients retain the usual AI delay and ordinary event die
notifications.

AI-owned results retain their normal acknowledgments. During playback, the
server holds each result for its [reading time](courtyard_presentations.md)
on the adjustable game clock. An AI promotion includes `intro_ms` for the
level change and `stop_ms` for the salary breakdown. The browser changes
pages at the first deadline and the server releases the result after both.

The local single-human courtyard launcher enables `set_game_speed` on
the default game. The server accepts this message only on the socket
assigned to player 0, with matching `game_id`, `player_id` and a numeric
`speed` of 1, 1.5 or 2. It changes pacing independently of game inputs
and presentation acknowledgements. The AI subprocesses respond without
sleeping. The game thread holds responses without playback and AI-owned
presentations for the configured delay, including the intro and individual
stops on shop tours.
A condition variable lets the WebSocket handler retime the remaining
delay when the rate changes. The setting is local to that session and
does not enter saved game state or affect multiplayer sessions.

The standalone Basic AI client retains its deliberately slower baseline than a
server-spawned match, but that baseline is also 35% longer: 0.675 seconds rather
than 0.5 seconds when no `--delay` is supplied directly. Its standalone
presentation default is likewise 1.35 seconds.

Lobby discovery is also socket-driven. Clients send `list_games` and receive
`games_list` summaries for public sessions that have not started or finished.
A host can mark a created session private with `public: false`, in which case
it can still be joined by exact `game_id` but will not appear in discovery. A
session host may force-start with `start_game` plus `game_id`; the server
converts unclaimed human slots into AI slots and then reuses the normal
AI-spawn/readiness path. The legacy `start_game` message without `game_id`
remains a no-op for local launcher compatibility.

Completed non-default sessions stay available while any client remains bound,
so final messages can drain normally. After the final connection leaves, the
session manager retires the session and its connection indexes, releasing the
game state, event history, player input, and process bookkeeping. The default
launcher session is exempt because its lifetime is owned by the server process.

### Target Multi-Game Architecture

A single server is capable of running multiple games. On startup, the server simply initializes itself with an empty dictionary of game instances, and waits for a client to send a start game request. Once a start game request is received, the server initializes a Game object with a random (unique) game id, adds it to the map, and returns the game id to the client. It adds the client that requested the game (from now on called the host) to the game and waits for the host to configure the game. Possible configurations are:

- How many players and how many NPCs  
- Public game (can be discovered by other clients without the id) or private (other clients must have the game id to join)  
- Gameplay options

Once the game is configured, a few things happen:

- If the game is with 1 player and the rest NPCs, the game immediately begins.  
- If it has multiple players  
  - And is a public game, it's marked as such and if a later client sends a “discover games” request, it will be returned in that response along with the rules summary.  
  - If it is a private game, will not be returned in discovery requests  
  - In either case, wait until the player slots fill up after “join game” requests. If it is taking too long, the host should be able to force start the game which will fill all empty player slots with NPC slots.  
- Once the game is starting, the NPCs will be chosen randomly or by the host’s choice.  
- Finally, the Game object takes over and begins with a BEGIN\_GAME() event that handles things like assigning turn order then adding all players to the board with initial positions and ready cash. From here on out, all gameplay logic is handled by that game object and the main server acts as a router for requests 

Note that a single client can support multiple players. Therefore, “connection id” is different from “player id”. The client will handle the logic of attaching the right player id to each message based on who is taking their turn.

## Gameplay

- The events must be designed so that after the initial BEGIN\_GAME() event, the event queue is never empty until the game is over.   
- When an event is popped off the queue, the event is handled by the server AND sent to all clients simultaneously.  
  - Each client that receives the event must play an animation (if the client supports animations) or otherwise communicate what happened to the player(s) on that client.  
  - If the event involves a player input, the server will be waiting until the relevant client responds with the player’s action.   
    - Upon receiving a player response, the server must validate that they made a valid option (in terms of game logic) every single time.  
    - (P2) Network traffic should be signed or encrypted so the server can verify that the response came from the expected client.  
  - If the event involves no player input, the server just continues execution of events and streams the events as they happen. Each client should build an internal event queue since they won’t be able to keep up with the server (due to network delay and playing animations). Thankfully the client queue can be “dumb” and simply reads the events exactly as they come, no logic necessary.   
    - The player input events will let the clients catch up since obviously the player won’t be able to input their action until the client reaches that point (explicitly, the client should PREVENT the player from inputting anything until they are actually supposed to be able to).

## AI Players and NPCs

“AI Players” and “NPCs” have different meanings in the context of the game. AI Players are competitors in the game playing against the player. NPCs on the other hand are features of the game that can appear even if all the players are human. For example cameo characters which spawn for a few turns, take unique actions, then leave.

### AI Players

All AI players for a game will be handled on a unique AI client, that is running on the same machine as the server. (P1) This client is responsible for handling the AI logic and eventually making them smart enough to compete with real players at a high level. (P0) During development, the AIs can just make random (but valid) moves. But still should run on their own AI client process. 

Note that the different AIs are supposed to have different personalities and skill levels. These will apply when that AI character is selected in an online or singleplayer (or even hypothetical AI only) match.

### NPC Players

In contrast, NPC players are controlled directly by the server, through events. They still have their own player ids though and take turns.

## Error Handling

- The server should ideally log all events it process, and communications with clients. This way we have maximum observability into its operations. 
- If a client disconnects or loses a message, it will not be able to recover from local event history alone. In that case, the client can send a `sync_request` message to the server for its `game_id`. The server responds with the authoritative `state_sync` snapshot for that game, and the client can jump to that point and continue from there. This also takes place during the start of the game.  
- If a client somehow sends an invalid response to the server, the server should give the client another try by sending a “please try again” response.   
  - If the client fails again, the server should respond with a state sync for that client  
- In case of an unrecoverable error from a client, that client should be replaced with an AI that acts on behalf of the player.  
- If the server runs into some type of state corruption that is caught, the whole game should be aborted.

## (P2) Single Player Mode

- Eventually a single player mode should be added, where the player plays against only other AIs. There should be unlockable boards, AIs, and achievements. Therefore each player should have a “progress” save file which tracks what they have unlocked. This design can be more thought out later. Just mentioning it now so we keep it in mind in case it influences any current decisions.  
  - One note: plan for save data to be stored client side so no persistent database is needed on the server side.

# Code Representations of Data

Most data in the game on the server side will be represented with python dataclasses. The benefit of this   
is that converting to/from json is super easy with the standard python library. Here is how the core game state class will look:

`@dataclass`  
`class GameState:`  
	`current_player: int, # the id of the current player`  
	`board_state: BoardState,`  
	`stock_state: StockState,`  
	`player_state: [PlayerState],`  
	`events: EventState`

`@dataclass`  
`class BoardState:`  
	`max_dice_roll: int, # 4-9`  
	`promotion_info: PromotionInfo,`  
	`target_networth: int, # the goal networth of the game`  
	`max_bankruptcies, int # the number of players that can bankrupt before the game automatically ends`  
	`venture_board: VentureBoard, # todo. only applicable in a normal (not spheres) game`  
	`squares: [SquareInfo]`

`@dataclass`  
`class SquareInfo:`  
	`position: (int, int) # x, y position of the square (for display purposes only, doesn’t affect functionality)`  
	`waypoints: [Waypoint]`  
	`type: SquareType, # the type of the square`  
`statuses: [SquareStatus], # empty list if this square has no current status effects`  
	`### BEGIN SQUARE SPECIFIC FIELDS ###`  
	`### Property fields ###`  
	`owner: int | None, # the id of the player that owns this, or None if it is unowned/unownable`	  
	`value: int | None, # if this is a property, it’s current value`  
	`district: int | None, # if this is a property, the id of the district it belongs to`  
	  
	  
	
