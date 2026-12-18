import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { createElement } from "react";
import { renderToReadableStream } from "react-dom/server";
import { build } from "vite";
import type { GameClientState } from "../src/useGameClient.ts";
import { screens } from "../src/trodain/screens.ts";

// Compile in memory so the gallery uses the application's real JSX, JSON and
// asset imports. SSR never runs effects, so simulate the WebGL load completing.
const bundle = await build({
  root: fileURLToPath(new URL("../", import.meta.url)),
  configFile: false,
  logLevel: "error",
  define: { "import.meta.env.DEV": "true" },
  plugins: [{
    name: "review-fixtures",
    enforce: "pre",
    transform(code, id) {
      if (id.endsWith("/src/App.tsx")) return code + `
        export { reviewPrompts } from "./trodain/reviewPrompts";
        export { reviewEvents } from "./trodain/reviewEvents";`;
      if (id.endsWith("/src/trodain/Court.tsx")) {
        return code.replace(/(\[ready,\s*setReady\]\s*=\s*useState\()false\)/, "$1true)");
      }
    },
  }],
  build: {
    ssr: "./src/App.tsx",
    write: false,
    rolldownOptions: { output: { codeSplitting: false, paths: id => import.meta.resolve(id) } },
  },
});
assert.ok("output" in bundle && bundle.output[0].type === "chunk");
type Gallery = typeof import("../src/App.tsx") & typeof import("../src/trodain/reviewPrompts.ts") &
  typeof import("../src/trodain/reviewEvents.ts");
const { default: App, reviewPrompts, reviewEvents }: Gallery = await import(
  "data:text/javascript;base64," + Buffer.from(bundle.output[0].code + "\n//# sourceURL=review.mjs").toString("base64")
);
const showcase = JSON.parse(readFileSync(new URL("../src/trodain/showcase.json", import.meta.url), "utf8"));

async function review(overrides: Partial<GameClientState>) {
  const client: Partial<GameClientState> = {
    status: "connected", playerId: 0, gameState: { ...showcase, current_player_index: 0 }, ...overrides,
  };
  const errors: unknown[] = [];
  const stream = await renderToReadableStream(createElement(App, {
    review: { client, next: () => assert.fail("Rendering advanced the review") },
  }), { onError: error => { errors.push(error); } });
  // Both the court and the arcade are lazy modules. Catch errors inside their
  // Suspense boundaries rather than accepting the loading screen as a pass.
  await stream.allReady;
  if (errors.length) throw errors[0];
  const html = (await new Response(stream).text()).replaceAll("<!-- -->", "").replace(/<script.*?<\/script>/gs, "");
  assert.ok(html.includes('class="th-hud" data-view="match"'), "Expected the live Trodain HUD");
  assert.ok(!/NaN|undefined|Infinity|Join Local Match|Play match|Open Tools/.test(html));
  return html;
}

test("review prompts cover every supported server decision", () => {
  assert.deepEqual(reviewPrompts.map(prompt => prompt.type).sort(), Object.keys(screens).sort());
});

for (const prompt of reviewPrompts) {
  test("App review • " + prompt.type, async () => {
    const html = await review({ pendingRequest: prompt });
    if (screens[prompt.type] === "hud") {
      assert.ok(html.includes(`data-prompt="${prompt.type}"`));
      assert.ok(!html.includes('class="game-side"'));
    } else {
      assert.ok(html.includes('class="game-side"'));
      assert.ok(html.includes("panel action-panel"));
    }
    const section = html.slice(html.indexOf(screens[prompt.type] === "hud" ? 'class="th-slot"' : "panel action-panel"));
    if (prompt.type === "CHOOSE_PATH") {
      assert.ok(section.includes("Move with WASD"));
      assert.ok(section.includes("Undo step"));
    } else {
      assert.ok(/<button\b(?![^>]*disabled=)[^>]*>/.test(section), "Expected an enabled action");
    }
    assert.ok(!/No investment available|No open venture cards|Watching the Board/.test(section));
  });
}

const eventDetails: Record<string, string[]> = {
  venture_card_revealed: ["Lucky Roll"],
  promotion_completed: ["Level 4 to Level 5", "Total promotion salary"],
  "rent_payment-shop": ["Square #11"],
  "rent_payment-payouts": ["Square #25", "Commissions", "Stock dividends"],
  "stock_price_changed-rise": ["District D stock price rises!"],
  "stock_price_changed-fall": ["District D stock price falls!"],
  "suit_collected-heart": ["Player 0 collected Heart"],
  "suit_collected-wild": ["Player 0 collected Wild Suit"],
  arcade_intro: ["Suit Reels", "Spin the reels"],
  "arcade_result-pair": ["heart, club, heart", "+80"],
  "arcade_result-triple": ["spade, spade, spade", "+400"],
  "arcade_result-miss": ["club, diamond, heart", "No prize this time"],
  festival_begins: ["Game Event", "Festival Begins"],
};

test("the gallery retains all event variants with distinct request IDs", () => {
  assert.deepEqual(reviewEvents.map(event => event.requestId).sort(), Object.keys(eventDetails).sort());
});

for (const presentation of reviewEvents) {
  test("App review • " + presentation.requestId, async () => {
    const html = await review({ presentations: [presentation] });
    if (presentation.type === "suit_collected") {
      assert.ok(html.includes('class="suit-collection-effect'));
      assert.ok(!html.includes('role="dialog"'));
    } else {
      assert.equal(html.match(/role="dialog"/g)?.length, 1);
    }
    for (const detail of eventDetails[presentation.requestId]) assert.ok(html.includes(detail), detail);
  });
}
