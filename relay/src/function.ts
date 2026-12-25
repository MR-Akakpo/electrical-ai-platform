/** The relay as an Azure Function (Node.js, programming model v4). */

import Anthropic from "@anthropic-ai/sdk";
import { app, type HttpRequest, type HttpResponseInit } from "@azure/functions";

import { runTask } from "../../web/components/assistant/protocol.ts";
import { createHandler, readConfig } from "./handler.ts";

// The site has its own copy of the SDK, hence the cast below: same version, same class.
const client = new Anthropic(); // key from ANTHROPIC_API_KEY
const handle = createHandler(readConfig(process.env), (request, signal) => runTask(client as never, request, signal));

app.http("assistant", {
  route: "assistant",
  methods: ["POST", "OPTIONS"],
  authLevel: "anonymous", // the access code is checked by the handler
  handler: async (request: HttpRequest): Promise<HttpResponseInit> => {
    const response = await handle(
      new Request(request.url, {
        method: request.method,
        headers: Object.fromEntries(request.headers),
        body: request.method === "POST" ? await request.text() : undefined,
      }),
    );
    return { status: response.status, headers: Object.fromEntries(response.headers), body: await response.text() };
  },
});
