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
const { noticeBatch, noticeExpired } = await import("../src/trodain/CourtNotice.tsx").finally(() => hooks.deregister());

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

test("only negotiated outcomes can use the standalone transaction banner", () => {
  const { notices } = noticeBatch([], [
    "Deal accepted! Square 4 sold for 510G.", "Counter accepted! Square 9 sold for 700G.",
    "Trade accepted!", "Counter-trade accepted!", "Offer rejected.", "Trade rejected.", "Deal rejected.",
    "Player 1 bought 5 stock in district 2.", "Player 1 sold shop 2 to the bank.",
    "Player 1 gains 20% commission for 4 turns.",
  ], 1);
  assert.deepEqual(notices.filter(n => n.transaction).map(n => n.title), [
    "Deal accepted", "Deal accepted", "Trade accepted", "Trade accepted",
    "Offer declined", "Trade declined", "Deal declined",
  ]);
  assert.equal(notices[0].text, "Shop #4 sold for 510G");
  assert.deepEqual(notices.filter(n => !n.transaction).map(n => n.title),
    ["District C", "Shop sold", "Boon"]);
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

test("a stock receipt replaces exactly one matching trade notice, preserving legacy logs", () => {
  for (const [side, verb, opposite] of [["buy", "bought", "sold"], ["sell", "sold", "bought"]]) {
    const receipt = { player_id: 1, side, district_id: 2, quantity: 10 };
    const trade = `Player 1 ${verb} 10 stock in district 2.`;
    const other = [
      `Player 0 ${verb} 10 stock in district 2.`, `Player 1 ${verb} 10 stock in district 1.`,
      `Player 1 ${verb} 1 stock in district 2.`, `Player 1 ${opposite} 10 stock in district 2.`,
    ];
    assert.deepEqual(noticeBatch([], [trade], 1, receipt).notices, []);
    assert.deepEqual(noticeBatch([], [trade], 1).notices, [{ title: "District C", text: `Player 1 ${verb} 10 shares` }]);
    assert.deepEqual(noticeBatch([], [...other, trade, trade], 1, receipt), noticeBatch([], [...other, trade], 1));
  }
});

test("the investment receipt replaces its log with or without a later district quote", () => {
  const shown = { player_id: 2, square_id: 1, amount: 60 };
  const line = "Player 2 invested 60G in square 1!";
  for (const log of [line, line + " District 0 stock: 12 -> 13"]) {
    assert.deepEqual(noticeBatch([], [log], 2, shown).notices, []);
    assert.equal(noticeBatch([], [log], 2).notices[0].title, "Investment");
    for (const other of [{ player_id: 1 }, { square_id: 2 }, { amount: 61 }])
      assert.equal(noticeBatch([], [log], 2, { ...shown, ...other }).notices[0].title, "Investment");
  }
});

test("a hidden shortfall expires on settlement, even when the next player also owes money", () => {
  const { notices: [debt, sale] } = noticeBatch([], [
    "Player 0 has negative cash! Must sell assets.",
    "Player 0 sold 10 stock in district 1.",
    "--- Player 1's turn ---",
  ], 1);
  const players = (ready_cash: number, bankrupt = false) => [
    { player_id: 1, ready_cash: -10, bankrupt: false },
    { player_id: 0, ready_cash, bankrupt },
  ];
  assert.equal(debt.title, "Cash shortfall");
  assert.equal(noticeExpired(debt, players(-1)), false, "a partial sale still leaves a deficit");
  assert.equal(noticeExpired(debt, players(0)), true);
  assert.equal(noticeExpired(debt, players(1)), true);
  assert.equal(noticeExpired(debt, players(-1, true)), true);
  assert.equal(noticeExpired(sale, players(1)), false, "ordinary sale notices remain available on older servers");
});

test("movement, dedicated presentations and diagnostic messages stay out of notices", () => {
  assert.deepEqual(noticeBatch([], [
    "Moved to square 23 (TAKE_A_BREAK).", "Player 2 pays 45G rent to Player 0.",
    "Venture Card: Lucky Roll", "District 0 stock price went up by 10!",
    "[yellow]UNIMPLEMENTED: ARCADE square has no effect.[/yellow]", "Error: state unavailable",
  ], 0).notices, []);
});
