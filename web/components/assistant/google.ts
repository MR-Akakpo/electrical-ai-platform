/** The same two tasks on Google's Gemini API, with the visitor's own free key.
 *
 * Google counts its free quota per model and per day, and the best models have
 * a small one: when a model is out of quota, overloaded or withdrawn, the next
 * takes over. The answer names the model, because the last one is weaker. */

import { AssistantError, promptOf, type AssistantReply, type AssistantRequest } from "./protocol.ts";

/** Free of charge on aistudio.google.com/docs/pricing on 22 December 2026, best first. */
export const GOOGLE_MODELS = [
  { id: "gemini-helium", name: "Gemini Helium" },
  { id: "gemini-4-hydrogen", name: "Gemini 4 Hydrogen" },
  { id: "gemini-3.8-flash", name: "Gemini 3.8 Flash" },
  { id: "gemini-3.5-flash-lite", name: "Gemini 3.5 Flash-Lite" },
] as const;

const API = "https://generativelanguage.googleapis.com/v1beta/models";

export class GoogleError extends Error {
  readonly failure: "access" | "quota" | "busy";
  constructor(failure: "access" | "quota" | "busy") {
    super(failure);
    this.failure = failure;
  }
}

type Chunk = {
  promptFeedback?: { blockReason?: string };
  candidates?: { finishReason?: string; content?: { parts?: { text?: string; thought?: boolean }[] } }[];
};

const BLOCKED = ["SAFETY", "BLOCKLIST", "PROHIBITED_CONTENT", "SPII", "RECITATION"];

/** Text of a streamed answer. An answer cut short is an error, never a result. */
export function readAnswer(stream: string): string {
  let text = "";
  let end = "";
  for (const line of stream.split(/\r?\n/)) {
    if (!line.startsWith("data:")) continue;
    let chunk: Chunk;
    try {
      chunk = JSON.parse(line.slice(5)) as Chunk;
    } catch {
      throw new AssistantError("unreadable");
    }
    if (chunk.promptFeedback?.blockReason) throw new AssistantError("refused");
    const candidate = chunk.candidates?.[0];
    for (const part of candidate?.content?.parts ?? []) if (part.text && !part.thought) text += part.text;
    end = candidate?.finishReason ?? end;
  }
  if (BLOCKED.includes(end)) throw new AssistantError("refused");
  if (end === "MAX_TOKENS" || end === "CONTINUATION") throw new AssistantError("too_long");
  if (end !== "STOP" || !text) throw new AssistantError("unreadable");
  return text;
}

/** Throws AssistantError, GoogleError, or fetch's own error when the network fails. */
export async function runGoogle(key: string, request: AssistantRequest, signal?: AbortSignal): Promise<AssistantReply> {
  const { system, user, schema } = promptOf(request);
  const body = JSON.stringify({
    systemInstruction: { parts: [{ text: system }] },
    contents: [{ role: "user", parts: [{ text: user }] }],
    generationConfig: {
      maxOutputTokens: 65_536, // reasoning included
      thinkingConfig: { thinkingLevel: "MEDIUM" },
      ...(schema && { responseFormat: { text: { mimeType: "APPLICATION_JSON", schema } } }),
    },
  });
  let onlyQuota = true;
  for (const model of GOOGLE_MODELS) {
    const response = await fetch(`${API}/${model.id}:streamGenerateContent?alt=sse`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "x-goog-api-key": key },
      body,
      signal,
    });
    const answer = await response.text();
    if (response.ok) return { text: readAnswer(answer), cost_usd: 0, model: model.name };
    // An unknown key is a 400 here, as is a country Google does not serve.
    if (response.status === 401 || response.status === 403 || /API_KEY_INVALID|FAILED_PRECONDITION/.test(answer)) throw new GoogleError("access");
    if (response.status !== 429) onlyQuota = false;
  }
  throw new GoogleError(onlyQuota ? "quota" : "busy");
}
