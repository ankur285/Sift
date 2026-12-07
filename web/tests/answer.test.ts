// Run: npm test  (Node's built-in test runner; Node 22.6+ runs TypeScript directly)
import assert from "node:assert/strict";
import { test } from "node:test";
import { parseAnswer } from "../src/answer.ts";

test("plain paragraphs split on blank lines; single newlines join", () => {
  assert.deepEqual(parseAnswer("One [1].\nStill one.\n\nTwo [2]."), [
    { kind: "p", lines: ["One [1].", "Still one."] },
    { kind: "p", lines: ["Two [2]."] },
  ]);
});

test("bullets after an intro line become a list", () => {
  assert.deepEqual(parseAnswer("Common themes:\n- **Denied:** no refund [4]\n- Slow [5]\n\nOverall bad."), [
    { kind: "p", lines: ["Common themes:"] },
    { kind: "ul", lines: ["**Denied:** no refund [4]", "Slow [5]"] },
    { kind: "p", lines: ["Overall bad."] },
  ]);
});

test("empty answer gives no blocks", () => {
  assert.deepEqual(parseAnswer("\n\n"), []);
});
