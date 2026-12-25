import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { test } from "node:test";

import { createHandler, readConfig } from "../src/handler.ts";
import { AssistantError } from "../../web/components/assistant/protocol.ts";

const SITE = "https://site.example";
const hash = (code) => createHash("sha256").update(code).digest("hex");
const env = { ANTHROPIC_API_KEY: "secret-key", ALLOWED_ORIGINS: SITE, ACCESS_CODE_HASHES: hash("bureau-1"), DAILY_BUDGET_USD: "1" };
const ask = { task: "ask", language: "fr", model: "claude-opus-5-6", question: "Pourquoi ?", project: "{}" };
const post = (body = ask, { code = "bureau-1", origin = SITE } = {}) =>
  new Request("https://relay.example/assistant", { method: "POST", headers: { origin, "x-access-code": code }, body: JSON.stringify(body) });
const reply = async () => ({ text: "ok", cost_usd: 0.4 });

test("answers a holder of the code, on the site only", async () => {
  const handle = createHandler(readConfig(env), reply);
  const good = await handle(post());
  assert.equal(good.status, 200);
  assert.equal(good.headers.get("access-control-allow-origin"), SITE);
  assert.equal((await handle(post(ask, { code: "autre" }))).status, 401);
  assert.equal((await handle(post(ask, { code: "" }))).status, 401);
  assert.equal((await handle(post(ask, { origin: "https://other.example" }))).status, 403);
  const preflight = await handle(new Request("https://relay.example/assistant", { method: "OPTIONS", headers: { origin: SITE } }));
  assert.equal(preflight.status, 204);
});

test("refuses anything but the two tasks", async () => {
  const handle = createHandler(readConfig(env), () => assert.fail("must not reach the AI"));
  assert.equal((await handle(post({ ...ask, task: "chat" }))).status, 400);
  assert.equal((await handle(post({ messages: [] }))).status, 400);
  assert.equal((await handle(post({ ...ask, project: "x".repeat(1_000_001) }))).status, 413);
});

test("stops at the daily budget, resumes the next day", async () => {
  let time = Date.UTC(2026, 11, 22, 10);
  const handle = createHandler(readConfig(env), reply, () => time);
  for (const status of [200, 200, 200, 402]) assert.equal((await handle(post())).status, status);
  time += 24 * 3_600_000;
  assert.equal((await handle(post())).status, 200);
});

test("slows down someone who tries codes", async () => {
  const handle = createHandler(readConfig(env), reply, () => 0);
  for (let i = 0; i < 20; i += 1) await handle(post(ask, { code: `essai-${i}` }));
  assert.equal((await handle(post())).status, 429);
});

test("a failure never shows the provider's message", async (t) => {
  t.mock.method(console, "error", () => {});
  const fail = (error) => createHandler(readConfig(env), async () => Promise.reject(error))(post());
  const down = await fail(new Error("secret-key rejected"));
  assert.equal(down.status, 502);
  assert.ok(!(await down.text()).includes("secret"));
  assert.deepEqual(await (await fail(new AssistantError("refused"))).json(), { error: "refused" });
});

test("does not start half configured", () => {
  for (const name of Object.keys(env)) assert.throws(() => readConfig({ ...env, [name]: "" }));
  assert.throws(() => readConfig({ ...env, ACCESS_CODE_HASHES: "bureau-1" }));
});
