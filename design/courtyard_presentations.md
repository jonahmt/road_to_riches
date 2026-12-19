# Courtyard event windows

The comparison uses an 880 × 495 game picture. Coordinates below are the
upper-left corner followed by width × height, in pixels. The web values
are CSS border boxes, excluding the ink shadow. Text sizes are CSS font
sizes. The letterforms differ from the recording. A single scale factor
fits both dimensions to the viewport. Narrow screens reflow the contents
and leave room for the speed control.

## Receipts and board effects

| Screen and evidence | Reference | Web layout at 880 × 495 |
| --- | --- | --- |
| [District purchase, 11:31](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=691s) | Centered ownership message, approximately (145, 208), 592 × 78 | (144, 208.5), 592 × 78 with centered 20 px type. The seal and confirm control sit outside the text column. |
| [Trade confirmation, 10:54](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=654s) | (145, 209), 592 × 78 with centered 20 px text | Standalone deal and trade results use (144, 208.5), 592 × 78 with 20 px text. The roster moves down while this banner is visible. The same treatment for declined offers is an adaptation. |
| [Shop tour, 11:36](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=696s) | (136, 28), 608 × 90. Two lines centered near y = 62 and 86 | (136, 28), 608 × 90. Rent and capital use 20 px type with 24 px spacing. |
| First purchase, local slot 05 | At frame 9320 the offer is open. Samples 9345, 9362, 9380, 9402 and 9425 show the reveal and shop information without a top banner. The roster returns by 9447. | A 592 × 78 top banner still appears for 850 ms. The English message catalog includes a first-shop ordinal in entry 2841, which alone cannot establish that it appears here. |
| [Stock purchase, 12:21](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=741s) and [sale, 41:05](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=2465s) | Purchase confirmation near (145, 208), 592 × 78. Sale also pauses for confirmation. | Both use (144, 208.5), 592 × 78 and 20 px text. The receipt shows the filled order. Any market movement has its own window when the price changes. |
| [Rent, 12:26](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=746s) | (176, 30), 520 × 101. Names at (436, 58), amount at (436, 100). The local rent capture also shows signed bubbles beside the roster. | (176, 30), 520 × 101. Portraits and names use a centered 22 px line above the 40 px gold amount. Commission and dividend rows appear below this box. The roster animates net changes. The traveling coin remains a difference. |
| [Market drop, 41:35](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=2495s) and [rise, 44:06](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=2646s) | Quote (193, 32), 490 × 98. Holdings (197, 151), 486 × 95. | Same boxes, 21 px title and 37 px prices. Four 19 px share counts and 17 px signed changes remain visible even for empty holdings. The painted arrows retain the requested red and green. |
| [Investment, 44:00–44:05](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=2640s) | A top message reports shop value, then another reports rent and capital. Neither requires a button. | Two two-second messages at (144, 32), 592 × 78, with centered 20 px text. The camera stays on the shop through both. |

The dividend window in `ui_game_017` settles at scale 1. Its 505 × 128
layout units correspond to about 521 × 132 px. The two scene anchors
suggest a top edge near y = 135 or 161. The web strip starts at (176, 137)
and measures 520 × 128, leaving room for the roster. It keeps the 19 px
district heading, four 47 px portrait slots and 23 px amounts. A dash
means the server supplied no dividend for that seat. When both kinds of
payout occur, the commission list sits separately below the left side of
the strip. No dedicated commission pane was identified. Both use the
existing rent confirmation.

## Bank, suits and other notices

The local English bank layout (`ui_game_028`) and its animation keys
provide the promotion measurements. At rest the level and salary windows
reach scale 1, and the salary list finishes at the horizontal center.
Converting the 480-unit layout height to 495 px gives these estimates.
They are layout calculations, not measurements from a running Wii frame.

| Screen | Estimated reference | Web layout |
| --- | --- | --- |
| Promotion | (213, 104), 454 × 159 with four suits above the border | Same target, 19 px copy, 21 px heading and 48 px levels. The local player advances to the salary page. During AI playback the bank shows the level change for 1.7 game seconds, then the salary for 2.5. |
| Salary | Headline (151, 37), 578 × 83. Breakdown (223, 122), 433 × 144 | Headline (151, 36), 578 × 82. Breakdown centered below it at y ≈ 122 with 19 px labels and 21 px values. The additional comeback bonus and ready cash remain visible. |
| Suit pickup | The [41:10 sequence](https://www.youtube.com/watch?v=mdQQH9CjDlE&t=2470s) shows collection before card selection | Standard and wild suits update the roster immediately by request. No separate window or confirmation appears. |
| Festival and fallback messages | Festival is a gallery example with no matching English game message. The generic `ui_game_011` layout does not identify which events use it. | A centered 592 × 78 minimum banner uses 20 px type. Longer server descriptions expand the window. |
| Transient log notices | English messages 3091 and 3092 describe the Boon and Take a Break outcomes. They do not establish window position. | Short messages sit near the bottom at 45% of viewport width with 16 px text. They use the existing notice queue and disappear without confirmation. |

AI playback allows at least 2 game seconds for an order receipt, 2.6 for a
district price change, 2.2 for a rent payment and 2.8 for a venture reveal.
The server holds each result independently of the decision that led to it.
The viewer never needs to confirm an AI result.

Transaction notices keep the existing nonblocking 2.4-second timer. If a
menu, die, shop panel, route or overview takes priority, the notice uses
the ordinary compact placement. Small viewports keep the compact treatment.

The [sequence comparison](trodain_parity.md) covers timing and intentional
differences. The development gallery exposes the above events individually.
For a live check, advance the district banner to inspect the first shop,
turn the promotion page to inspect salary, and wait two game seconds on
investment to inspect its second message. The automated ceremony tests
check page transitions, payout grouping and confirmation ownership.
