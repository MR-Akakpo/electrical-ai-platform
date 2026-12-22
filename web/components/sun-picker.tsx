"use client";

import { useEffect, useId, useRef, useState } from "react";

import { Icon } from "@/components/icons";
import { num, type Source } from "@/components/guided-ui";
import { S, say } from "@/i18n/guided";
import type { Locale } from "@/i18n/messages";

export type Site = {
  names: string[];
  country: string;
  latitude: number;
  longitude: number;
  tilt_deg: number;
  worst_month: number;
  peak_sun_hours: number;
  sources: Source[];
};

const MIN_LETTERS = 2;
const LOWEST_USABLE = 0.5; // h a day, the least the calculation accepts

/** Rounded down, on the safe side: fewer hours of sun, more panels. */
export const siteHours = (site: Site) => Math.floor(site.peak_sun_hours * 10) / 10;

export function siteName(site: Site, locale: Locale): string {
  const name = site.names[{ fr: 0, en: 1, es: 2 }[locale]] ?? site.names[0];
  const country = new Intl.DisplayNames([locale], { type: "region", fallback: "code" }).of(site.country);
  return `${name}, ${country}`;
}

export function monthName(month: number, locale: Locale): string {
  return new Intl.DateTimeFormat(locale, { month: "long", timeZone: "UTC" }).format(Date.UTC(2026, month - 1, 15));
}

function coordinates(site: Site, locale: Locale): string {
  const west = { fr: "O", en: "W", es: "O" }[locale];
  return `${num(Math.abs(site.latitude), locale)}° ${site.latitude < 0 ? "S" : "N"}, ${num(Math.abs(site.longitude), locale)}° ${site.longitude < 0 ? west : "E"}`;
}

/** Finds the town, and gives the sunshine of its worst month. */
export function SunPicker({ apiUrl, locale, site, onPick }: { apiUrl: string; locale: Locale; site: Site | null; onPick: (site: Site | null) => void }) {
  const id = useId();
  const list = useRef<HTMLUListElement>(null);
  const [text, setText] = useState("");
  const [found, setFound] = useState<{ text: string; sites: Site[] | null } | null>(null);
  const query = text.trim();
  const active = query.length >= MIN_LETTERS;

  useEffect(() => {
    if (query.length < MIN_LETTERS) return;
    const abort = new AbortController();
    const timer = setTimeout(async () => {
      let sites: Site[] | null = null;
      try {
        const response = await fetch(`${apiUrl}/guided/sunshine?q=${encodeURIComponent(query)}`, { signal: abort.signal });
        if (response.ok) sites = (await response.json()) as Site[];
      } catch {
        // told below, like any other failure
      }
      if (!abort.signal.aborted) setFound({ text: query, sites });
    }, 200);
    return () => {
      clearTimeout(timer);
      abort.abort();
    };
  }, [apiUrl, query]);

  if (site) {
    const usable = siteHours(site) >= LOWEST_USABLE;
    const x = { month: monthName(site.worst_month, locale), h: num(siteHours(site), locale), t: String(site.tilt_deg) };
    return (
      <div className="g-site" aria-live="polite">
        <Icon name="sun" />
        <div>
          <strong>{siteName(site, locale)}</strong>
          <p>{say(usable ? S.siteFound : S.siteDark, locale, x)}</p>
          {usable && <p className="g-help">{say(site.latitude >= 0 ? S.siteSouth : S.siteNorth, locale, x)}</p>}
        </div>
        <button
          type="button"
          onClick={() => {
            setText("");
            onPick(null);
          }}
        >
          {say(S.siteChange, locale)}
        </button>
      </div>
    );
  }

  const sites = active && found?.text === query ? found.sites : undefined;
  return (
    <div className="g-town">
      <div className="g-field">
        <label htmlFor={id}>{say(S.town, locale)}</label>
        <input
          id={id}
          type="search"
          autoComplete="off"
          value={text}
          placeholder={say(S.townExample, locale)}
          aria-describedby={`${id}-help`}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key !== "Enter" || !sites?.length) return;
            e.preventDefault(); // else the same press clicks the button that gets the focus
            // Homonyms are common: one more press confirms the right country.
            if (sites.length === 1) onPick(sites[0]);
            else list.current?.querySelector("button")?.focus();
          }}
        />
        <small id={`${id}-help`} className="g-help">
          {say(S.townHelp, locale)}
        </small>
      </div>
      <div aria-live="polite">
        {sites === null && <p className="g-help">{say(S.townOffline, locale)}</p>}
        {sites?.length === 0 && <p className="g-help">{say(S.townNone, locale)}</p>}
        {sites && sites.length > 0 && (
          <ul className="g-towns" ref={list}>
            {sites.map((s) => (
              <li key={`${s.names[0]}${s.latitude}${s.longitude}`}>
                <button type="button" onClick={() => onPick(s)}>
                  <span>{siteName(s, locale)}</span>
                  <small>{coordinates(s, locale)}</small>
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
