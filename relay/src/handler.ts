/** The relay keeps the AI key on a server and answers the site's two tasks,
 * for the holders of an access code. The prompts are its own (protocol.ts):
 * whatever it receives, it cannot be used as a general access to the AI. */

import Anthropic from "@anthropic-ai/sdk";
import { createHash, timingSafeEqual } from "node:crypto";

import { AssistantError, toRequest, type AssistantReply, type AssistantRequest } from "../../web/components/assistant/protocol.ts";

export type Config = {
  origins: string[]; // addresses of the site
  codes: string[]; // SHA-256 of each access code, in hexadecimal
  dailyUsd: number; // spending after which the relay stops until the next day
};

type Run = (request: AssistantRequest, signal: AbortSignal) => Promise<AssistantReply>;

const MAX_BODY = 1_000_000;
const MAX_FAILURES = 20; // wrong codes per hour, all visitors together

export function readConfig(env: Record<string, string | undefined>): Config {
  const list = (value: string | undefined) => (value ?? "").split(",").map((x) => x.trim()).filter(Boolean);
  const config = { origins: list(env.ALLOWED_ORIGINS), codes: list(env.ACCESS_CODE_HASHES).map((c) => c.toLowerCase()), dailyUsd: Number(env.DAILY_BUDGET_USD) };
  if (!env.ANTHROPIC_API_KEY) throw new Error("ANTHROPIC_API_KEY is missing");
  if (!config.origins.length) throw new Error("ALLOWED_ORIGINS is missing");
  if (!config.codes.length || !config.codes.every((c) => /^[0-9a-f]{64}$/.test(c))) throw new Error("ACCESS_CODE_HASHES must hold SHA-256 hashes");
  if (!(config.dailyUsd > 0)) throw new Error("DAILY_BUDGET_USD must be above 0");
  return config;
}

export function createHandler(config: Config, run: Run, now: () => number = Date.now) {
  // Kept in memory: an instance that restarts or a second instance counts from
  // zero. The spend limit set at the AI provider is the one that always holds.
  let day = "";
  let spent = 0;
  let hour = 0;
  let failures = 0;

  const isCode = (code: string) => {
    const hash = createHash("sha256").update(code).digest();
    return config.codes.map((c) => timingSafeEqual(hash, Buffer.from(c, "hex"))).includes(true);
  };

  return async function handle(request: Request): Promise<Response> {
    const origin = request.headers.get("origin") ?? "";
    const headers: Record<string, string> = { Vary: "Origin", "Cache-Control": "no-store" };
    if (!config.origins.includes(origin)) return Response.json({ error: "access" }, { status: 403, headers });
    headers["Access-Control-Allow-Origin"] = origin;
    if (request.method === "OPTIONS") {
      Object.assign(headers, { "Access-Control-Allow-Methods": "POST", "Access-Control-Allow-Headers": "content-type, x-access-code", "Access-Control-Max-Age": "3600" });
      return new Response(null, { status: 204, headers });
    }
    const refuse = (error: string, status: number) => Response.json({ error }, { status, headers });

    const time = now();
    const currentHour = Math.floor(time / 3_600_000);
    if (currentHour !== hour) [hour, failures] = [currentHour, 0];
    if (failures >= MAX_FAILURES) return refuse("busy", 429);
    if (!isCode(request.headers.get("x-access-code") ?? "")) {
      failures += 1;
      return refuse("access", 401);
    }
    const today = new Date(time).toISOString().slice(0, 10);
    if (today !== day) [day, spent] = [today, 0];
    if (spent >= config.dailyUsd) return refuse("credit", 402);

    if (Number(request.headers.get("content-length")) > MAX_BODY) return refuse("too_long", 413);
    const body = await request.text();
    if (body.length > MAX_BODY) return refuse("too_long", 413);
    let parsed: AssistantRequest | null = null;
    try {
      parsed = toRequest(JSON.parse(body));
    } catch {
      /* not JSON */
    }
    if (!parsed) return refuse("unreadable", 400);

    try {
      const reply = await run(parsed, request.signal);
      spent += reply.cost_usd;
      return Response.json(reply, { headers });
    } catch (error) {
      if (error instanceof AssistantError) return refuse(error.code, 422);
      // The provider's message can name the account: it stays in the server's log.
      console.error(error instanceof Error ? `${error.name}: ${error.message}` : "unknown error");
      if (error instanceof Anthropic.RateLimitError) return refuse("busy", 429);
      if (error instanceof Anthropic.APIError && /credit balance|billing/i.test(error.message)) return refuse("credit", 402);
      return refuse("busy", 502);
    }
  };
}
