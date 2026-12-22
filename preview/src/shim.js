// Browser-only edition: requests to the API are answered by worker.mjs, on the
// visitor's own machine. Loaded before the application, which is unchanged.
(() => {
  const API = "https://moteur.local";
  const TEXT = {
    fr: {
      updated: "Une nouvelle version est disponible.",
      update: "Mettre à jour",
      loading: "Préparation du moteur de calcul",
      starting: "Démarrage du moteur de calcul…",
      failed: "Le moteur de calcul n'a pas pu démarrer. Rechargez la page, de préférence dans une version récente de Chrome, Edge, Firefox ou Safari.",
      print: "L'impression et l'export PDF ne sont pas possibles dans cet aperçu.",
    },
    en: {
      updated: "A new version is available.",
      update: "Update",
      loading: "Preparing the calculation engine",
      starting: "Starting the calculation engine…",
      failed: "The calculation engine could not start. Reload the page, preferably in a recent Chrome, Edge, Firefox or Safari.",
      print: "Printing and PDF export are not available in this preview.",
    },
    es: {
      updated: "Hay una nueva versión disponible.",
      update: "Actualizar",
      loading: "Preparando el motor de cálculo",
      starting: "Iniciando el motor de cálculo…",
      failed: "El motor de cálculo no pudo iniciarse. Recargue la página, preferiblemente en una versión reciente de Chrome, Edge, Firefox o Safari.",
      print: "La impresión y la exportación a PDF no están disponibles en esta vista previa.",
    },
  };
  const text = () => TEXT[document.documentElement.lang] ?? TEXT.fr;

  // A discreet note in the corner: the page can be read and filled in meanwhile.
  let note, bar;
  function show(message, ratio) {
    if (!note) {
      note = document.createElement("div");
      note.setAttribute("role", "status");
      note.className = "no-print";
      note.style.cssText =
        "position:fixed;right:16px;bottom:16px;z-index:1000;max-width:min(360px,calc(100vw - 32px));" +
        "padding:12px 16px;border-radius:10px;color:#fff;background:#13151b;" +
        "font:500 14px/1.4 Archivo Variable,system-ui,sans-serif;box-shadow:0 6px 24px rgb(0 0 0/.25)";
      bar = document.createElement("div");
      note.append(document.createElement("span"), bar);
      bar.style.cssText =
        "height:3px;margin-top:8px;border-radius:2px;background:#9db0ff;transform-origin:left;transition:transform .2s";
      document.documentElement.append(note);
    }
    note.hidden = false;
    note.firstChild.textContent = message;
    bar.hidden = ratio === undefined;
    bar.style.transform = `scaleX(${ratio ?? 0})`;
  }

  const pending = new Map();
  let failed = false;
  let nextId = 1;

  function fail() {
    failed = true;
    show(text().failed);
    for (const { reject } of pending.values()) reject(new TypeError("engine unavailable"));
    pending.clear();
  }

  // Answers prepared at build time for what the page asks when it opens.
  const first = fetch("./moteur/first-answers.json")
    .then((response) => (response.ok ? response.json() : {}))
    .catch(() => ({}));

  // The engine is heavy: it starts once the page itself has arrived.
  let worker;
  const outbox = [];
  const post = (message) => (worker ? worker.postMessage(message) : outbox.push(message));
  function startWorker() {
    worker = new Worker("./moteur/worker.mjs", { type: "module" });
    worker.onerror = fail;
    worker.onmessage = receive;
    for (const message of outbox) worker.postMessage(message);
  }
  if (document.readyState === "complete") startWorker();
  else window.addEventListener("load", startWorker, { once: true });

  function receive({ data }) {
    if (data.type === "progress") {
      if (data.ratio >= 1) show(text().starting, 1);
      else show(`${text().loading} : ${Math.floor(data.ratio * 100)} %`, data.ratio);
    } else if (data.type === "ready") {
      if (note) note.hidden = true;
      keepOffline();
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
        request.resolve(answer(data.status, data.body));
      }
    }
  }

  // Once everything has arrived, sw.js keeps a copy: the site then opens without
  // a connection. A new version waits until the visitor accepts it, so that a
  // page never mixes two versions.
  async function keepOffline() {
    if (!navigator.serviceWorker) return;
    try {
      const registration = await navigator.serviceWorker.register("./sw.js", { updateViaCache: "none" });
      const offer = () => registration.waiting && navigator.serviceWorker.controller && showUpdate(registration);
      offer();
      registration.addEventListener("updatefound", () => {
        registration.installing?.addEventListener("statechange", offer);
      });
    } catch (error) {
      console.info("offline copy unavailable:", error);
    }
  }

  function showUpdate(registration) {
    show(text().updated);
    if (note.querySelector("button")) return;
    const button = document.createElement("button");
    button.textContent = text().update;
    button.style.cssText =
      "margin-top:8px;padding:8px 14px;border:0;border-radius:8px;font:inherit;color:#13151b;background:#fff;cursor:pointer";
    button.onclick = () => {
      navigator.serviceWorker.addEventListener("controllerchange", () => location.reload(), { once: true });
      registration.waiting?.postMessage("activate");
    };
    note.append(button);
  }

  const networkFetch = window.fetch.bind(window);
  window.fetch = (input, init = {}) => {
    const url = String(input?.url ?? input);
    if (!url.startsWith(API)) return networkFetch(input, init);
    const message = {
      id: nextId++,
      method: init.method ?? "GET",
      path: url.slice(API.length),
      body: init.body ?? "",
    };
    return first.then((known) => {
      const body = known[`${message.method} ${message.path} ${message.body}`];
      init.signal?.throwIfAborted();
      return body === undefined ? ask(message, init.signal) : answer(200, body);
    });
  };

  const answer = (status, body) =>
    new Response(body, { status, headers: { "Content-Type": "application/json" } });

  function ask(message, signal) {
    const { id } = message;
    return new Promise((resolve, reject) => {
      if (failed) return reject(new TypeError("engine unavailable"));
      pending.set(id, { resolve, reject });
      signal?.addEventListener("abort", () => {
        if (!pending.delete(id)) return;
        post({ type: "cancel", id });
        reject(signal.reason);
      });
      post(message);
    });
  }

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
    setTimeout(() => (note.hidden = true), 6000);
  };
})();
