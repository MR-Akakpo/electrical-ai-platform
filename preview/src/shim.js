// Browser-only edition: requests to the API are answered by worker.mjs, on the
// visitor's own machine. Loaded before the application, which is unchanged.
(() => {
  const API = "https://moteur.local";
  const TEXT = {
    fr: {
      loading: "Chargement du moteur de calcul",
      starting: "Démarrage du moteur de calcul…",
      failed: "Le moteur de calcul n'a pas pu démarrer. Rechargez la page, de préférence dans une version récente de Chrome, Edge, Firefox ou Safari.",
      print: "L'impression et l'export PDF ne sont pas possibles dans cet aperçu.",
    },
    en: {
      loading: "Loading the calculation engine",
      starting: "Starting the calculation engine…",
      failed: "The calculation engine could not start. Reload the page, preferably in a recent Chrome, Edge, Firefox or Safari.",
      print: "Printing and PDF export are not available in this preview.",
    },
    es: {
      loading: "Cargando el motor de cálculo",
      starting: "Iniciando el motor de cálculo…",
      failed: "El motor de cálculo no pudo iniciarse. Recargue la página, preferiblemente en una versión reciente de Chrome, Edge, Firefox o Safari.",
      print: "La impresión y la exportación a PDF no están disponibles en esta vista previa.",
    },
  };
  const text = () => TEXT[document.documentElement.lang] ?? TEXT.fr;

  let bar;
  function show(message, ratio) {
    if (!bar) {
      bar = document.createElement("div");
      bar.setAttribute("role", "status");
      bar.className = "no-print";
      bar.style.cssText =
        "position:fixed;left:0;right:0;bottom:0;z-index:1000;padding:12px 16px;color:#fff;" +
        "background:#14304f;font:15px/1.4 system-ui,sans-serif;text-align:center";
      document.documentElement.append(bar);
    }
    bar.hidden = false;
    bar.textContent = message;
    bar.style.backgroundImage =
      ratio === undefined ? "none" : `linear-gradient(90deg,#1f6f5c ${ratio * 100}%,transparent 0)`;
  }

  const worker = new Worker("./moteur/worker.mjs", { type: "module" });
  const pending = new Map();
  let failed = false;
  let nextId = 1;

  function fail() {
    failed = true;
    show(text().failed);
    for (const { reject } of pending.values()) reject(new TypeError("engine unavailable"));
    pending.clear();
  }

  worker.onerror = fail;
  worker.onmessage = ({ data }) => {
    if (data.type === "progress") {
      const mb = (bytes) => (bytes / 1e6).toFixed(0);
      if (data.received >= data.total) show(text().starting);
      else {
        show(`${text().loading} (${mb(data.received)} / ${mb(data.total)} Mo)`, data.received / data.total);
      }
    } else if (data.type === "ready") {
      if (bar) bar.hidden = true;
    } else if (data.type === "failed") {
      console.error(data.message);
      fail();
    } else if (data.type === "answer") {
      const request = pending.get(data.id);
      pending.delete(data.id);
      if (!request) return;
      if (data.error) {
        console.error(data.error);
        request.reject(new TypeError(data.error));
      } else {
        request.resolve(
          new Response(data.body, {
            status: data.status,
            headers: { "Content-Type": "application/json" },
          }),
        );
      }
    }
  };

  const networkFetch = window.fetch.bind(window);
  window.fetch = (input, init = {}) => {
    const url = String(input?.url ?? input);
    if (!url.startsWith(API)) return networkFetch(input, init);
    return new Promise((resolve, reject) => {
      const { signal } = init;
      const aborted = () => new DOMException("Aborted", "AbortError");
      if (failed) return reject(new TypeError("engine unavailable"));
      if (signal?.aborted) return reject(aborted());
      const id = nextId++;
      pending.set(id, { resolve, reject });
      signal?.addEventListener("abort", () => {
        if (!pending.delete(id)) return;
        worker.postMessage({ type: "cancel", id });
        reject(aborted());
      });
      worker.postMessage({
        id,
        method: init.method ?? "GET",
        path: url.slice(API.length),
        body: init.body ?? "",
      });
    });
  };

  // Inside a claude.ai preview, direct downloads and printing are blocked:
  // files go through the viewer's own save dialog, and printing says so.
  const inViewer = () => Boolean(window.claude?.use);
  const blobs = new Map();
  const createObjectURL = URL.createObjectURL.bind(URL);
  const revokeObjectURL = URL.revokeObjectURL.bind(URL);
  URL.createObjectURL = (blob) => {
    const url = createObjectURL(blob);
    blobs.set(url, blob);
    return url;
  };
  URL.revokeObjectURL = (url) => {
    blobs.delete(url);
    revokeObjectURL(url);
  };
  const click = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = function () {
    const blob = this.download && blobs.get(this.href);
    if (!blob || !inViewer()) return click.call(this);
    const filename = this.download;
    window.claude
      .use("downloads")
      .then((downloads) => downloads?.save({ filename, data: blob }))
      .catch((error) => console.warn("save declined", error));
  };
  const print = window.print.bind(window);
  window.print = () => {
    if (!inViewer()) return print();
    show(text().print);
    setTimeout(() => (bar.hidden = true), 6000);
  };
})();
