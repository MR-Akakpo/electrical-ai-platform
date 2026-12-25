/** Access to the AI. The public site holds no key: the visitor uses their own
 * (it stays in this browser and goes to the AI provider only), or the address
 * of a relay that keeps the key on a server (relay/) with an access code. */

import { GoogleError, runGoogle } from "./google";
import { AssistantError, DEFAULT_MODEL, MODELS, runTask, type AssistantReply, type AssistantRequest, type ModelId } from "./protocol";

export type Provider = "google" | "anthropic";
export type Connection =
  | { kind: "key"; provider: Provider; key: string }
  | { kind: "relay"; url: string; code: string };
/** `model` is for Claude; google.ts picks its own. */
export type Settings = { connection: Connection | null; model: ModelId };

const KEY = "assistant-v1";

export function readSettings(): Settings {
  try {
    const saved = JSON.parse(window.sessionStorage.getItem(KEY) ?? window.localStorage.getItem(KEY) ?? "null") as Partial<Settings> | null;
    const c = saved?.connection;
    const valid =
      c?.kind === "key" ? typeof c.key === "string" && (c.provider === "google" || c.provider === "anthropic") : c?.kind === "relay" && typeof c.url === "string" && typeof c.code === "string";
    return { connection: valid && c ? c : null, model: saved?.model && Object.hasOwn(MODELS, saved.model) ? saved.model : DEFAULT_MODEL };
  } catch {
    return { connection: null, model: DEFAULT_MODEL };
  }
}

/** `remember`: kept on this computer; otherwise forgotten when the tab closes. */
export function saveSettings(settings: Settings, remember: boolean) {
  window.localStorage.removeItem(KEY);
  window.sessionStorage.removeItem(KEY);
  if (settings.connection) (remember ? window.localStorage : window.sessionStorage).setItem(KEY, JSON.stringify(settings));
}

export function isRemembered(): boolean {
  return window.localStorage.getItem(KEY) !== null;
}

/** The relay must be reached over https (http only on this computer, for tests). */
export function isRelayAddress(url: string): boolean {
  try {
    const { protocol, hostname } = new URL(url);
    return protocol === "https:" || (protocol === "http:" && hostname === "localhost");
  } catch {
    return false;
  }
}

export type Failure = "access" | "credit" | "quota" | "busy" | "network" | "refused" | "too_long" | "unreadable";

export class AccessError extends Error {
  readonly failure: Failure;
  constructor(failure: Failure) {
    super(failure);
    this.failure = failure;
  }
}

function failureOf(status: number, detail: string): Failure {
  if (status === 401 || status === 403) return "access";
  if (status === 402 || /credit balance|billing/i.test(detail)) return "credit";
  if (status === 413) return "too_long";
  if (status === 429 || status >= 500) return "busy";
  return "unreadable";
}

export async function askAi(settings: Settings, request: AssistantRequest, signal: AbortSignal): Promise<AssistantReply> {
  const { connection } = settings;
  if (!connection) throw new AccessError("access");
  if (connection.kind === "relay") {
    let response: Response;
    try {
      response = await fetch(connection.url, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Access-Code": connection.code },
        body: JSON.stringify(request),
        signal,
      });
    } catch (error) {
      if (signal.aborted) throw error;
      throw new AccessError("network");
    }
    const body = (await response.json().catch(() => null)) as (Partial<AssistantReply> & { error?: Failure }) | null;
    if (!response.ok) throw new AccessError(body?.error ?? failureOf(response.status, ""));
    if (typeof body?.text !== "string") throw new AccessError("unreadable");
    return { text: body.text, cost_usd: Number(body.cost_usd) || 0 };
  }
  if (connection.provider === "google") {
    try {
      return await runGoogle(connection.key, request, signal);
    } catch (error) {
      if (signal.aborted) throw error;
      if (error instanceof AssistantError) throw new AccessError(error.code);
      throw new AccessError(error instanceof GoogleError ? error.failure : "network");
    }
  }
  const { default: Anthropic } = await import("@anthropic-ai/sdk");
  // The key belongs to the visitor who typed it, so it may be used in their browser.
  const client = new Anthropic({ apiKey: connection.key, dangerouslyAllowBrowser: true });
  try {
    return await runTask(client, request, signal);
  } catch (error) {
    if (signal.aborted) throw error;
    if (error instanceof AssistantError) throw new AccessError(error.code);
    if (error instanceof Anthropic.APIConnectionError) throw new AccessError("network");
    if (error instanceof Anthropic.APIError) throw new AccessError(failureOf(error.status ?? 500, error.message));
    throw new AccessError("unreadable");
  }
}
