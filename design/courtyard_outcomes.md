# Venture, Arcade and final standings

Measurements use an 880 × 495 game image. Each box gives its upper-left
corner followed by width × height in pixels. Web measurements come from
static Chromium renders of the courtyard components with the gallery
snapshots. Text bounds use DOM ranges, which include the font's vertical
metrics. Font sizes are CSS pixels. They need not match the visible height
of painted letters.

## Venture

The original 780 × 448 frames are in
`.runtime/experiments/fortune-street-graphics/.runtime/finance-ui-review/venture/`.
The files `reference-grid.png`, `reference-selected.png` and
`reference-reveal-9720.png` show the progression also described in
`timeline.md`. Scaling the width to 880 and trimming about 5 px at each
vertical edge gives these approximate reference positions.

| Screen | Wii evidence | Courtyard |
| --- | --- | --- |
| Pick a card | Frame 9650 has a short prompt near (55, 30), then a centered 8 × 8 grid near (262, 94), 356 × 367. Each cell is about 38 × 39. | Prompt (55, 34), 318 × 38. The 19 px line starts at (70, 42). Grid (262, 97), 356 × 356 with 38 px square cells. The roster shifts right to keep names visible. |
| Selected or claimed | A red cursor encloses the selection. Around frame 9680 the face starts changing. The selected card number is visible by frame 9720. | The outlined selection remains in its cell. The claim control below the grid shows the coordinate and any line bonus. Claimed cells display their owner's number and color. A full grid offers no actions. |
| Reveal | Frame 9720 keeps the grid dimmed behind a card at about (337, 58), 209 wide. A pale explanation at (144, 308), about 592 × 135 covers the card's lower edge. | The dim grid occupies the original selector position. The illustrated face starts at (336, 62), 209 × 246. The example number occupies (463, 78), 61 × 20. The 20 px Lucky Roll title is centered near y = 280. Explanation (144, 307), 592 × 133. The 20 px description centers at y = 373. Continue sits below it. |

The English board archive's `ui_game_027c` locates the square board at
a vertical offset of −29 on the 640 × 480 root. It includes a 334-square
outer window and 292-square inner window. `ui_game_027` has a 180 × 240
image pane and 86 × 21 and 38 × 21 label and number panes. The adjoining
`ui_game_011` message layout has a 580 × 135 window with a 504-unit text
width. Final sizing follows the captured frame.

The revealed grid uses `venture_grid.cells` from the snapshot, with an
unmarked grid if the snapshot omits it. The protocol sends ownership and
the drawn card separately, without a mapping from card numbers to cell
coordinates. The web view therefore shows the number on the illustrated
card only. In a courtyard match with decision playback enabled, the CPU
opens the same selector. Its cursor starts at the first free cell and
moves one column or row per step to the accepted answer. The grid shows
the selected coordinate and bonus, then confirms automatically before
the card reveal. Keyboard and pointer controls stay inactive during playback.

## Arcade

| Stage | Reference measurement | Courtyard at 880 × 495 |
| --- | --- | --- |
| [Introduction at 9:37](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=577s) | Reels (290, 155), 164 × 162. Payout chart (513, 161), 163 × 155. Instruction (145, 366), 592 × 110. | Same three boxes. The 20 px instruction occupies (291, 409), 300 × 22. Payouts use 22 px type. |
| [Spin at 9:45](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=585s) | Reels (220, 109), 255 × 245. Chart (536, 132), 216 × 210. No visible caption. | Same reel and chart boxes. The live status remains available to assistive technology. Payouts use 25 px type. |
| [Outcome at 9:54](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=594s) | Cabinet spans x = 140–725. Reels (240, 90), 235 × 230. Chart (518, 105), 186 × 213. Message (145, 365), 590 × 87. | Same boxes. The pair, triple and miss examples center at (440, 408) in 20 px type, with text widths 133, 147 and 183 respectively. Continue occupies the lower right. |

The local `mg_slot.cmparc` contains a generic dialog and test backdrop.
The recording supplies the cabinet positions. The courtyard retains its
own suit artwork and two payout categories. Only the center line shows
the supplied outcome. Payout examples use the supplied prizes, with a dash
for a missing prize. Reels stop after 1.2, 1.7 and 2.2 game seconds.
Reduced motion presents the outcome immediately. The gallery exercises
these presentations without adding a new live minigame trigger.

## Final standings

| Screen | Wii evidence | Courtyard |
| --- | --- | --- |
| [Winner at 2:00:15](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=7215s) | Separate two-line announcement at (142, 33), 592 × 96, about 20 px type. | The existing single screen combines the winner and table. The heading at (142, 9), 592 × 64 fits above the target. You win, opponent win and no winner use centered 20 px type. |
| [Final table at 2:00:40](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=7240s) | Target (300, 85), 400 × 50. Portraits and ranks (320, 150), 412 × 49. Labels (147, 199), 173 × 190. | Same boxes in all three outcomes. The 20 px target label and 28 px value center at (500, 110). Four 103 × 49 headers use the courtyard portraits. |
| Table text | Labels end at x = 310. Amounts end at x = 415, 518, 621 and 724. Row centers near y = 217, 243, 270, 296, 344 and 371. | The 16 px labels and 20 px amounts have the same right edges. Label centers measured at y = 217, 243, 270, 296, 344 and 370. The 15 px name row also identifies eliminated players. |
| Exit | Close near (60, 435), 187 × 20. | Back to courtyard has a 187 × 35 hit area at (60, 428). Its 16 px text occupies (80, 435), 146 × 19. |

The English `game_sequence_result_EN.arc` layouts `ui_game_049_scene`
and `ui_game_049` confirm 100-unit column spacing, 41-square portraits,
148 × 22.1 label panes and 85.8 × 22.8 numeric panes. The recorded sixth
row is upcoming salary. No upcoming salary is supplied at match end,
so that row retains the player's name and Out status. The server declares
the winner. Ranking still uses net worth, with tied positions shared.
A winner can have a lower net-worth rank. The winner's column receives a
gold outline.

## Compact checks

Portrait and short screens reflow the controls. The picker can hide the
locator to keep all 64 choices reachable. The cabinet keeps the reels
and chart side by side, with a separate row for confirmation. The table
keeps all four columns. Static renders checked for overlapping text, text
outside the viewport and obscured button centers at 1440 × 688, 1280 × 720,
1024 × 600, 880 × 495, 844 × 390, 647 × 485, 594 × 712, 390 × 844 and
320 × 660. These checks cover the gallery examples, not every possible
server string or animation frame.
