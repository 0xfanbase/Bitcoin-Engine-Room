const { deskSentence, parseBands } = require("../../assets/cycle-desk.js");
const assert = require("node:assert/strict");
const test = require("node:test");

const clock = {
  phase: "unconfirmed_past_window",
  top_window: { computable: false },
  stepped_multiple_illustration: { n: 3, multiple: 3, is_forecast: false },
};

test("empty desk does not invent a position", () => {
  const text = deskSentence(clock, { bands: "", coins: "" });
  assert.match(text, /No private bands/);
  assert.doesNotMatch(text, /\bbuy\b/i);
});

test("a typed band is compared to the phase and is not a forecast", () => {
  const text = deskSentence(clock, { bands: "150000, 175000", coins: "1" });
  assert.match(text, /unconfirmed_past_window/);
  assert.match(text, /Designated trough: none/);
  assert.match(text, /\$150,000/);
  assert.match(text, /not a forecast/);
  assert.match(text, /no add rule/);
  assert.match(text, /\$150,000/);
  assert.doesNotMatch(text, /\bbuy\b/i);
  assert.deepEqual(parseBands("150000, 175000"), [150000, 175000]);
});
