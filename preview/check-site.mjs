// Opens the site in Chrome like a visitor: one calculation, one complete project and
// its PDF report. Without an address, serves and checks preview/dist.
// Usage: node preview/check-site.mjs [https://address-of-the-site/]
import { writeFile } from "node:fs/promises";
import { openChrome, serveDist } from "./serve.mjs";

const server = process.argv[2] ? null : await serveDist();
const site = process.argv[2] ?? server.url;
const browser = await openChrome();
try {
  const page = await browser.newPage();
  page.setDefaultTimeout(90_000);
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("response", (r) => r.status() >= 400 && errors.push(`${r.status()} ${r.url()}`));
  // The page prints for real; here, keep it in its printing state and let Chrome make the PDF.
  await page.addInitScript(() => {
    window.print = () => {
      window.printing = document.body.dataset.print;
    };
  });

  const opened = await page.goto(site);
  if (!opened.ok()) throw new Error(`${site} answered ${opened.status()}`);
  await page.locator(".hero-result .badge").waitFor();
  console.log(`home page: ${(await page.locator(".hero-result svg").first().textContent()).trim()}`);

  await page.goto(new URL("#project", site).href);
  await page.locator(".assistant > summary").click();
  await page.getByRole("button", { name: "Exemple", exact: true }).and(page.locator(".assistant button")).click();
  await page.getByRole("button", { name: "Lire sans IA" }).click();
  await page.getByRole("button", { name: "Ajouter 5 départs au projet" }).click();
  console.log("assistant: example read and added");
  const report = page.getByRole("button", { name: /Note de calcul du projet/ });
  await report.and(page.locator(":enabled")).click();
  await page.waitForFunction(() => window.printing);
  await page.evaluate(() => (document.body.dataset.print = window.printing));
  const pdf = await page.pdf({ preferCSSPageSize: true, printBackground: true });
  if (process.env.PDF_PATH) await writeFile(process.env.PDF_PATH, pdf);
  const pages = pdf.toString("latin1").match(/\/Type\s*\/Page\b/g)?.length ?? 0;
  if (pages < 2) throw new Error(`project report: ${pages} page(s), expected several`);
  console.log(`project report: ${pages} pages, ${Math.round(pdf.length / 1024)} kB`);
  if (errors.length) throw new Error(errors.join("\n"));
  console.log(`${site} works`);
} finally {
  await browser.close();
  server?.close();
}
