"use client";

import { useEffect, useState, useSyncExternalStore } from "react";

import { Calculators } from "@/components/calculators";
import { CircuitNote } from "@/components/circuit-note";
import { GuidedCircuit, INITIAL, circuitRequest, type CircuitReply } from "@/components/guided-circuit";
import { GuidedSolar } from "@/components/guided-solar";
import { useAnswer } from "@/components/guided-ui";
import { Icon } from "@/components/icons";
import { ProjectEditor } from "@/components/project-editor";
import { QuickStart } from "@/components/quick-start";
import { CARDS, HOME, NAV, STANDARD_TEXT, VIEWS, say, type View } from "@/i18n/guided";
import { defaultLocale, isLocale, locales, messages, type Locale } from "@/i18n/messages";

type Standard = {
  id: string;
  name: string;
  documents: string[];
  regions: string[];
  extends: string | null;
  default_frequency_hz: number;
  default_unit_system: string;
  data_status: string;
  tables_required: number;
  tables_verified: number;
  tables_provisional: number;
};

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const LOCALE_KEY = "locale";
const LOCALE_EVENT = "locale-change";

function subscribeLocale(onChange: () => void) {
  window.addEventListener("storage", onChange);
  window.addEventListener(LOCALE_EVENT, onChange);
  return () => {
    window.removeEventListener("storage", onChange);
    window.removeEventListener(LOCALE_EVENT, onChange);
  };
}

function readLocale(): Locale {
  const saved = window.localStorage.getItem(LOCALE_KEY);
  return isLocale(saved) ? saved : defaultLocale;
}

function saveLocale(locale: Locale) {
  window.localStorage.setItem(LOCALE_KEY, locale);
  window.dispatchEvent(new Event(LOCALE_EVENT));
}

// The view is in the address (#circuit): links, "back" and bookmarks work.
function subscribeView(onChange: () => void) {
  window.addEventListener("hashchange", onChange);
  return () => window.removeEventListener("hashchange", onChange);
}

function readView(): View {
  const id = window.location.hash.slice(1);
  return VIEWS.find((view) => view === id) ?? "home";
}

export function Home() {
  const view = useSyncExternalStore<View>(subscribeView, readView, () => "home");
  const locale = useSyncExternalStore(subscribeLocale, readLocale, () => defaultLocale);
  const [standards, setStandards] = useState<Standard[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [circuit, setCircuit] = useState(INITIAL);
  const reply = useAnswer<CircuitReply>(`${API_URL}/guided/circuit`, circuitRequest(circuit));
  const t = messages[locale];
  const answers = {
    form: circuit,
    set: (change: Partial<typeof INITIAL>) =>
      setCircuit((form) => ({ ...form, ...("value" in change || "length" in change ? { sample: false } : {}), ...change })),
    reply,
    locale,
  };

  useEffect(() => {
    document.documentElement.lang = locale;
  }, [locale]);

  useEffect(() => {
    window.scrollTo(0, 0);
    // On a narrow screen the menu scrolls sideways: show the current entry.
    const nav = document.querySelector<HTMLElement>(".nav");
    const current = nav?.querySelector<HTMLElement>("[aria-current]");
    if (nav && current) nav.scrollLeft = current.offsetLeft - nav.offsetLeft - (nav.clientWidth - current.offsetWidth) / 2;
  }, [view]);

  useEffect(() => {
    fetch(`${API_URL}/standards`)
      .then((response) => {
        if (!response.ok) throw new Error(String(response.status));
        return response.json() as Promise<Standard[]>;
      })
      .then(setStandards)
      .catch(() => setFailed(true));
  }, []);

  return (
    <main className="page" data-view={view}>
      <header className="topbar">
        <a className="brand" href="#home">
          <svg viewBox="0 0 32 32" width="32" height="32" aria-hidden="true">
            <rect width="32" height="32" rx="7" className="brand-ground" />
            <path d="M16 3v7M16 22v7M10 10h12v12H10zM12.5 12.5l7 7" className="brand-line" />
          </svg>
          {t.title}
        </a>
        <nav className="nav" aria-label={say(HOME.nav, locale)}>
          {VIEWS.map((id) => (
            <a key={id} href={`#${id}`} aria-current={id === view ? "page" : undefined}>
              {say(NAV[id], locale)}
            </a>
          ))}
        </nav>
        <select className="language" aria-label={t.language} value={locale} onChange={(event) => saveLocale(event.target.value as Locale)}>
          {locales.map((code) => (
            <option key={code} value={code}>
              {messages[code].languageName}
            </option>
          ))}
        </select>
      </header>

      {/* Every view stays mounted and guided.css hides the others: what the user
          typed is still there when they come back. */}
      <QuickStart {...answers} />
      <section className="start" data-view="home">
        <h2>{say(HOME.choices, locale)}</h2>
        <p className="g-lead">{say(HOME.lead, locale)}</p>
        <div className="start-cards">
          {CARDS.map((card) => (
            <a key={card.view} href={`#${card.view}`} className="start-card">
              <Icon name={card.view} size={32} />
              <span>
                <strong>{say(card.title, locale)}</strong>
                <span>{say(card.body, locale)}</span>
                <small>{say(card.level, locale)}</small>
              </span>
            </a>
          ))}
        </div>
      </section>

      <GuidedCircuit {...answers} />
      <GuidedSolar apiUrl={API_URL} locale={locale} />
      <ProjectEditor apiUrl={API_URL} locale={locale} />

      <section data-view="standards">
        <h2>{t.standardsTitle}</h2>
        <p>{t.standardsIntro}</p>
        {failed && <p className="error">{t.apiUnavailable}</p>}
        {!failed && standards === null && <p>{t.loading}</p>}
        <div className="grid">
          {standards?.map((standard) => (
            <article key={standard.id} className="card">
              <h3>{standard.id === "iec" ? say(["Cœur IEC", "IEC core", "Núcleo IEC"], locale) : standard.name}</h3>
              <p className="regions">{(STANDARD_TEXT[standard.id]?.regions ?? []).map((r) => say(r, locale)).join(" · ") || standard.regions.join(" · ")}</p>
              <ul>
                {(STANDARD_TEXT[standard.id]?.documents.map((d) => say(d, locale)) ?? standard.documents).map((document) => (
                  <li key={document}>{document}</li>
                ))}
              </ul>
              <dl>
                {standard.extends && (
                  <>
                    <dt>{t.extends}</dt>
                    <dd>{standard.extends.toUpperCase()}</dd>
                  </>
                )}
                <dt>{t.frequency}</dt>
                <dd>{standard.default_frequency_hz} Hz</dd>
                <dt>{t.units}</dt>
                <dd>{t.unitSystem[standard.default_unit_system] ?? standard.default_unit_system}</dd>
              </dl>
              <p className={`status status-${standard.data_status}`}>
                {t.dataStatus[standard.data_status] ?? standard.data_status}
              </p>
              {standard.tables_required > 0 && (
                <p className="coverage">
                  {t.tablesVerified
                    .replace("{verified}", String(standard.tables_verified))
                    .replace("{required}", String(standard.tables_required))}
                </p>
              )}
              {standard.tables_provisional > 0 && (
                <p className="coverage provisional">
                  {t.tablesProvisional.replace("{count}", String(standard.tables_provisional))}
                </p>
              )}
            </article>
          ))}
        </div>
      </section>

      <Calculators apiUrl={API_URL} locale={locale} t={t} />
      <div data-view="tools">
        <CircuitNote apiUrl={API_URL} locale={locale} t={t} />
      </div>

      <section className="principle" data-view="standards">
        <h2>{t.principleTitle}</h2>
        <p>{t.principle}</p>
      </section>
    </main>
  );
}
