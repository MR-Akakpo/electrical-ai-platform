"use client";

import { useEffect, useRef, type ReactNode } from "react";

/** A button that opens a short list of actions; closes on a choice, Escape or a click elsewhere. */
export function Menu({ label, children }: { label: string; children: ReactNode }) {
  const root = useRef<HTMLDetailsElement>(null);
  useEffect(() => {
    const close = (event: Event) => {
      const menu = root.current;
      if (!menu?.open) return;
      if (event instanceof KeyboardEvent) {
        if (event.key !== "Escape") return;
        menu.querySelector("summary")?.focus();
      } else if (menu.contains(event.target as Node)) return;
      menu.open = false;
    };
    document.addEventListener("pointerdown", close);
    document.addEventListener("keydown", close);
    return () => {
      document.removeEventListener("pointerdown", close);
      document.removeEventListener("keydown", close);
    };
  }, []);
  return (
    <details className="menu" ref={root}>
      <summary>{label}</summary>
      <div
        className="menu-list"
        onClick={(event) => {
          if ((event.target as Element).closest("button") && root.current) root.current.open = false;
        }}
      >
        {children}
      </div>
    </details>
  );
}
