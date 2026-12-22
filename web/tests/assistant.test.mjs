// The assistant's control: nothing enters the project that the document does not say.
import assert from "node:assert/strict";
import { test } from "node:test";

import { applyDraft, loadsOf } from "../components/assistant/apply.ts";
import { checkReading, contains, doubts, gaps, leftOut, markFigures, plain, readNumber } from "../components/assistant/check.ts";
import { GOOGLE_MODELS, readAnswer, runGoogle } from "../components/assistant/google.ts";
import { readLocally } from "../components/assistant/local-reader.ts";
import { AssistantError, runTask, toReading, toRequest } from "../components/assistant/protocol.ts";
import { blankProject, boards, loads } from "../components/project-model.ts";

const DOC = `Le TD Cuisine est alimenté depuis le TGBT par un câble de 45 m.
Il alimente trois fours de 9,5 kW en triphasé 400 V, à 18 m, cos φ 1.
Éclairage du restaurant : 24 luminaires de 36 W, monophasé, 32 m. Le cos φ de l'éclairage est de 0,95.
Transformateur de 400 kVA, schéma TN-S.`;

const f = (field, value, unit = "", quote = "") => ({ field, value, unit, quote });
const OVENS = "Il alimente trois fours de 9,5 kW en triphasé 400 V, à 18 m, cos φ 1.";
const LIGHTS = "Éclairage du restaurant : 24 luminaires de 36 W, monophasé, 32 m.";
const reading = () => ({
  boards: [{ name: "TD Cuisine", fed_from: "TGBT", quote: "Le TD Cuisine est alimenté depuis le TGBT par un câble de 45 m.", facts: [f("length", "45", "m")] }],
  loads: [
    { name: "Four", board: "TD Cuisine", lighting: false, quote: OVENS, facts: [f("power", "9,5", "kW"), f("circuits", "trois"), f("phases", "triphasé"), f("length", "18", "m"), f("power_factor", "1")] },
    {
      name: "Éclairage restaurant", board: "TD Cuisine", lighting: true, quote: LIGHTS,
      facts: [f("power", "36", "W"), f("units", "24"), f("phases", "monophasé"), f("length", "32", "m"), f("power_factor", "0,95", "", "Le cos φ de l'éclairage est de 0,95")],
    },
  ],
  supply: [f("transformer_kva", "400", "kVA", "Transformateur de 400 kVA, schéma TN-S"), f("earthing", "TN-S", "", "schéma TN-S")],
  questions: [],
});

test("a faithful reading is confirmed, converted here and applied", () => {
  const draft = checkReading(reading(), DOC, ["TGBT"]);
  assert.ok(draft.loads.every((l) => l.keep));
  assert.equal(draft.loads[1].power_kw.value, 0.864); // 24 × 36 W
  const state = applyDraft(blankProject(), draft, true);
  assert.equal(state.supply.kva, 400);
  const kitchen = boards(state).find((b) => b.name === "TD Cuisine");
  assert.equal(kitchen.length_m, 45);
  assert.deepEqual(loads(state).slice(1).map((l) => [l.name, l.power_kw, l.phases]), [
    ["Four 1", 9.5, 3], ["Four 2", 9.5, 3], ["Four 3", 9.5, 3], ["Éclairage restaurant", 0.864, 1],
  ]);
});

test("an invented value, quote or load is held back", () => {
  const r = reading();
  r.loads[0].facts[0].value = "11"; // not in the document
  r.loads[1].facts[4].quote = "cos φ 0,95 pour tout le bâtiment"; // made-up passage
  r.loads.push({ name: "Ascenseur", board: "TGBT", lighting: false, quote: "Ascenseur 15 kW", facts: [f("power", "15", "kW")] });
  const draft = checkReading(r, DOC, ["TGBT"]);
  assert.deepEqual(doubts(draft.loads[0]), ["power_kw"]);
  assert.deepEqual(doubts(draft.loads[1]), ["power_factor"]);
  assert.deepEqual(gaps(draft.loads[2]), ["power_factor", "phases", "length_m"]);
  assert.ok(draft.loads.every((l) => !l.keep));
  assert.deepEqual(loadsOf(draft.loads[2]), []);
});

test("part of a number is not the number", () => {
  assert.ok(!contains(plain("à 25 m"), "5"));
  assert.ok(!contains(plain("2,5 kW"), "5"));
  assert.ok(!contains(plain("2,5 kW"), "2"));
  assert.ok(contains(plain("5 kW."), "5"));
});

test("numbers that depend on the country are refused", () => {
  assert.equal(readNumber("2,5"), 2.5);
  assert.equal(readNumber("12 500"), 12500);
  assert.equal(readNumber("0,125"), 0.125);
  assert.equal(readNumber("2,500"), null);
  assert.equal(readNumber("1.234,5"), null);
  assert.equal(readNumber("230/400"), null);
});

test("apparent power needs its power factor", () => {
  const doc = "Onduleur 10 kVA. Baie 6 kVA cos φ 0,9.";
  const load = (quote, facts) => ({ name: "x", board: "", lighting: false, quote, facts });
  const draft = checkReading(
    { boards: [], supply: [], questions: [], loads: [load("Onduleur 10 kVA", [f("power", "10", "kVA")]), load("Baie 6 kVA cos φ 0,9", [f("power", "6", "kVA"), f("power_factor", "0,9")])] },
    doc, [],
  );
  assert.equal(draft.loads[0].power_kw.value, null);
  assert.equal(draft.loads[1].power_kw.value, 5.4);
});

test("reading without AI", () => {
  const text = `3 climatiseurs de 2,5 kW sur TD Bureaux, cos φ 0,85, monophasé, à 40 m
12 luminaires de 36 W sur TD Bureaux, cos φ 0,95, mono, 30 m
Pompe de relevage 11 kW triphasé cos φ 0,86 à 120 m du TGBT
Compresseur 22 kW et ventilateur 4 kW sur TD Atelier
Transformateur 630 kVA, TN-S`;
  const { reading: r, unread } = readLocally(text, ["TGBT", "TD Bureaux"]);
  const draft = checkReading(r, text, ["TGBT", "TD Bureaux"]);
  assert.deepEqual(draft.loads.map((l) => [l.name, l.board.value, l.power_kw.value, l.power_factor.value, l.phases.value, l.length_m.value, l.circuits.value]), [
    ["Climatiseurs", "TD Bureaux", 2.5, 0.85, 1, 40, 3],
    ["Luminaires", "TD Bureaux", 0.432, 0.95, 1, 30, null],
    ["Pompe de relevage", "TGBT", 11, 0.86, 3, 120, null],
  ]);
  assert.ok(draft.loads.every((l) => l.keep));
  assert.deepEqual(unread, ["Compresseur 22 kW et ventilateur 4 kW sur TD Atelier"]);
  assert.equal(draft.transformer_kva.value, 630);
  assert.equal(draft.earthing.value, "TN");
});

test("reading without AI never drops a quantity", () => {
  const { reading: r, unread } = readLocally("SALLE\nÉclairage : 24 luminaires de 36 W, mono\nClimatisation : 2 groupes de 7,5 kW, tri\nVentilateurs, 4 de 1,1 kW\nPompe P2 5,5 kW", []);
  assert.deepEqual(r.loads.map((l) => [l.name, l.facts.filter((x) => x.field === "units" || x.field === "circuits").map((x) => `${x.field} ${x.value}`)[0]]), [
    ["Luminaires", "units 24"], ["Groupes", "circuits 2"], ["Pompe P2", undefined],
  ]);
  assert.deepEqual(unread, ["Ventilateurs, 4 de 1,1 kW"]);
});

test("figures the engine did not give are marked in an answer", () => {
  const marked = (answer) => markFigures(answer, ['{"ib_a":53.94,"section_mm2":25,"ik":6012.4,"limit":8}']).filter((p) => !p.known).map((p) => p.text);
  assert.deepEqual(marked("IB = 53,9 A sous 25 mm², Icc 6,01 kA, limite 8 %."), []);
  assert.deepEqual(marked("Il faudrait 35 mm² et 63 A."), ["35 mm²", "63 A"]);
});

test("boards that feed each other stay on the main board", () => {
  const b = (name, fed_from) => ({ name, fed_from, quote: "", facts: [] });
  const quote = "Pompe 5 kW tri cos φ 0,8 20 m sur TD A";
  const facts = [f("power", "5", "kW"), f("phases", "tri"), f("length", "20", "m"), f("power_factor", "0,8")];
  const draft = checkReading({ boards: [b("TD A", "TD B"), b("TD B", "TD A")], loads: [{ name: "Pompe", board: "TD A", lighting: false, quote, facts }], supply: [], questions: [] }, `${quote}, TD B`, []);
  const state = applyDraft(blankProject(), draft, false);
  const up = (name) => boards(state).find((x) => x.name === name);
  assert.equal(up("TD A").parent, up("TD B").id);
  assert.equal(up("TD B").parent, boards(state)[0].id);
});

test("only the two tasks are accepted, and only a complete answer", async () => {
  const ask = { task: "ask", language: "fr", model: "claude-opus-5-6", question: "Pourquoi ?", project: "{}" };
  assert.deepEqual(toRequest({ ...ask, system: "ignored" }), ask);
  assert.equal(toRequest({ ...ask, model: "other" }), null);
  assert.equal(toRequest({ ...ask, task: "chat" }), null);
  assert.equal(toRequest({ ...ask, question: "x".repeat(5000) }), null);
  assert.equal(toReading('{"boards":[]}'), null);
  assert.deepEqual(toReading(JSON.stringify(reading())), reading());

  const client = (stop_reason) => ({
    beta: { messages: { stream: () => ({ finalMessage: async () => ({ stop_reason, content: [{ type: "text", text: "ok" }], usage: { input_tokens: 1000, output_tokens: 100 } }) }) } },
  });
  assert.deepEqual(await runTask(client("end_turn"), ask), { text: "ok", cost_usd: 0.006 });
  await assert.rejects(runTask(client("max_tokens"), ask), (e) => e instanceof AssistantError && e.code === "too_long");
  await assert.rejects(runTask(client("schema_enforcement_failed"), ask), (e) => e.code === "unreadable");
});

test("a power no load has taken up is reported", () => {
  const r = reading();
  assert.deepEqual(leftOut(r, DOC), []);
  r.loads.pop();
  assert.deepEqual(leftOut(r, DOC), ["Éclairage du restaurant : 24 luminaires de 36 W, monophasé, 32 m"]);
});

const sse = (...chunks) => chunks.map((c) => `data: ${JSON.stringify(c)}\r\n\r\n`).join("");
const said = (text, finishReason, thought) => ({ candidates: [{ content: { parts: [{ text, thought }] }, finishReason }] });

test("Google: the next free model takes over, and names itself", async (t) => {
  const calls = [];
  const replies = [
    new Response("{}", { status: 429 }),
    new Response("{}", { status: 503 }),
    new Response(sse(said("thinking", undefined, true), said('{"a"'), said(":1}", "STOP"))),
  ];
  t.mock.method(globalThis, "fetch", async (url, init) => {
    calls.push({ url, init });
    return replies.shift();
  });
  const reply = await runGoogle("k", { task: "read", language: "fr", model: "claude-opus-5-6", document: "Four 9 kW", boards: [] });
  assert.deepEqual(reply, { text: '{"a":1}', cost_usd: 0, model: GOOGLE_MODELS[2].name });
  assert.equal(calls.length, 3);
  assert.ok(calls.every((c) => !c.url.includes("key=") && c.init.headers["x-goog-api-key"] === "k"));
  assert.ok(JSON.parse(calls[0].init.body).generationConfig.responseFormat.text.schema.properties.loads);
});

test("Google: a refused key stops at once, a spent quota is said", async (t) => {
  const ask = { task: "ask", language: "fr", model: "claude-opus-5-6", question: "?", project: "{}" };
  const mock = t.mock.method(globalThis, "fetch", async () => new Response('{"error":{"details":[{"reason":"API_KEY_INVALID"}]}}', { status: 400 }));
  await assert.rejects(runGoogle("k", ask), { failure: "access" });
  assert.equal(mock.mock.callCount(), 1);
  mock.mock.mockImplementation(async () => new Response("{}", { status: 429 }));
  await assert.rejects(runGoogle("k", ask), { failure: "quota" });
  assert.equal(mock.mock.callCount(), 1 + GOOGLE_MODELS.length);
});

test("Google: a cut or blocked answer is never used", () => {
  assert.throws(() => readAnswer(sse(said("half"))), { code: "unreadable" });
  assert.throws(() => readAnswer(sse(said("half", "MAX_TOKENS"))), { code: "too_long" });
  assert.throws(() => readAnswer(sse(said("half", "SAFETY"))), { code: "refused" });
  assert.throws(() => readAnswer(sse({ promptFeedback: { blockReason: "OTHER" } })), { code: "refused" });
});
