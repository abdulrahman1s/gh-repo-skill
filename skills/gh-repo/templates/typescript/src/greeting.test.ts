import assert from "node:assert/strict";
import { test } from "node:test";
import { greeting } from "./greeting.ts";

test("greets", () => {
  assert.equal(greeting("you"), "Hello, you!");
});
