import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { registerHooks } from "node:module";
import { test } from "node:test";
import ts from "typescript";

const hooks = registerHooks({
  resolve(specifier, context, next) {
    if (specifier === "../stockOverlay" || specifier === "./gameClock") return next(specifier + ".ts", context);
    return next(specifier, context);
  },
  load(url, context, next) {
    if (url.endsWith("/notice.css")) return { format: "module", source: "", shortCircuit: true };
    if (url.endsWith("/CourtNotice.tsx")) {
      const { outputText } = ts.transpileModule(readFileSync(new URL(url), "utf8"), {
        compilerOptions: { jsx: ts.JsxEmit.ReactJSX, module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 },
      });
      return { format: "module", source: outputText, shortCircuit: true };
    }
    return next(url, context);
  },
});
const { noticeBatch } = await import("../src/trodain/CourtNotice.tsx").finally(() => hooks.deregister());

test("Boon and Take a Break keep the correct player even when the turn has already advanced", () => {
  const logs = ["--- Player 2's turn ---", "Landed on square 15 (BOON)", "Player 2 gains 20% commission for 4 turns.",
    "--- Player 3's turn ---", "Landed on square 23 (TAKE_A_BREAK)", "--- Player 0's turn ---"];
  assert.deepEqual(noticeBatch([], logs, 0).notices, [
    { title: "Boon", text: "Player 2 earns 20% commission for 4 turns" },
    { title: "Take a Break", text: "Player 3’s shops close for one round" },
  ]);
});

test("status expiration batches group reopened shops", () => {
  const logs = ["Player 0's commission status expired.\nSquare 1's closed status expired.\nSquare 2's closed status expired."];
  assert.deepEqual(noticeBatch([], logs, 0).notices.map(n => n.text), ["Player 0 no longer earns commission", "2 shops reopened"]);
});

test("rolling log trims and movement undo never replay old purchases", () => {
  const before = ["Game started!", "Player 0 bought shop at square 15!", "Player 1 bought 5 stock in district 1."];
  const next = [...before.slice(1), "Player 3 sold 1 stock in district 4."];
  assert.deepEqual(noticeBatch(before, next, 3).notices, [{ title: "District E", text: "Player 3 sold 1 share" }]);
  assert.deepEqual(noticeBatch(before, before.slice(0, 1), 0), { notices: [], retracted: true });
  assert.deepEqual(noticeBatch(before, [...before.slice(0, 2), next[2]], 3), {
    notices: [{ title: "District E", text: "Player 3 sold 1 share" }], retracted: true,
  });
  assert.deepEqual(noticeBatch(before, before, 0).notices, []);
});

test("investments, buyouts, deals, liquidations and venture rewards get short notices", () => {
  const logs = [
    "Player 1 invested 220G in square 2! District 0 stock: 15 -> 18",
    "Player 3 forced buyout of square 10!",
    "Counter accepted! Square 4 sold for 510G.",
    "Player 1 won the liquidation auction for square 14 at 450G.",
    "Player 3 completed a line! Bonus: 90G!",
    "Rolled 4 — received 160G!",
  ];
  assert.deepEqual(noticeBatch([], logs, 3).notices.map(n => n.title),
    ["Investment", "Buyout", "Deal accepted", "Auction won", "Venture bonus", "Lucky Roll"]);
});

test("growth replaces only its own sale log, with old-server buyout notices preserved", () => {
  for (const [verb, title] of [["bought shop at", "Shop purchased"], ["forced buyout of", "Buyout"]]) {
    const sale = `Player 3 ${verb} square 10!`;
    const shown = { buyer_id: 3, square_id: 10 };
    assert.deepEqual(noticeBatch([], [sale], 3, shown).notices, []);
    assert.equal(noticeBatch([], [sale], 3).notices[0].title, title);
    const others = [`Player 2 ${verb} square 10!`, `Player 3 ${verb} square 11!`];
    assert.deepEqual(
      noticeBatch([], [...others, sale, sale], 3, shown).notices,
      noticeBatch([], [...others, sale], 3).notices,
    );
  }
});

test("movement, dedicated presentations and diagnostic messages stay out of notices", () => {
  assert.deepEqual(noticeBatch([], [
    "Moved to square 23 (TAKE_A_BREAK).", "Player 2 pays 45G rent to Player 0.",
    "Venture Card: Lucky Roll", "District 0 stock price went up by 10!",
    "[yellow]UNIMPLEMENTED: ARCADE square has no effect.[/yellow]", "Error: state unavailable",
  ], 0).notices, []);
});
