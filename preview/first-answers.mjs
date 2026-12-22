// Opens the built site and keeps the answers to what it asks on opening (standards,
// form descriptions, worked examples). The shim gives them at once to the next
// visitors, while the engine loads. The engine itself computed them, from the same
// sources: a question that changes simply goes to the engine.
import { writeFile } from "node:fs/promises";
import { openChrome, serveDist } from "./serve.mjs";

const QUIET_MS = 1500;
const server = await serveDist();
const browser = await openChrome();
try {
  const page = await browser.newPage();
  await page.addInitScript(() => {
    const asked = new Map();
    const answers = (window.firstAnswers = {});
    window.lastExchange = Infinity;
    window.Worker = class extends Worker {
      constructor(...options) {
        super(...options);
        this.addEventListener("message", ({ data }) => {
          if (data.type !== "answer" || !asked.has(data.id)) return;
          if (data.status === 200) answers[asked.get(data.id)] = data.body;
          asked.delete(data.id);
          window.lastExchange = asked.size ? Infinity : performance.now();
        });
      }
      postMessage(message) {
        if (message.type === "cancel") asked.delete(message.id);
        else {
          asked.set(message.id, `${message.method} ${message.path} ${message.body}`);
          window.lastExchange = Infinity;
        }
        super.postMessage(message);
      }
    };
  });
  await page.goto(server.url);
  await page.waitForFunction((quiet) => performance.now() - window.lastExchange > quiet, QUIET_MS, { timeout: 90_000 });
  const answers = await page.evaluate(() => window.firstAnswers);
  if (Object.keys(answers).length < 3) throw new Error(`only ${Object.keys(answers).length} first answers`);
  const text = JSON.stringify(answers);
  await writeFile(new URL("./dist/moteur/first-answers.json", import.meta.url), text);
  console.log(`first answers: ${Object.keys(answers).map((k) => k.slice(0, 30)).join(", ")} (${Math.round(text.length / 1024)} kB)`);
} finally {
  await browser.close();
  server.close();
}
