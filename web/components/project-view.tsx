"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";

import type { ProjectText } from "@/i18n/project";

export type ViewName = "diagram" | "table" | "review";
const KEY = "project-view";
const SMALLEST_READABLE = 0.8; // below it the labels of the diagram cannot be read
const STEP = 1.25;
const RANGE = [0.3, 2.5] as const;

export function savedView(): ViewName {
  const saved = window.localStorage.getItem(KEY);
  return saved === "table" || saved === "review" ? saved : "diagram";
}

export function ViewSwitch({ view, onChange, review, text }: { view: ViewName; onChange: (view: ViewName) => void; review: string; text: ProjectText }) {
  return (
    <div className="view-switch" role="group" aria-label={text.view}>
      {(["diagram", "table", "review"] as const).map((v) => (
        <button
          key={v}
          type="button"
          aria-pressed={v === view}
          onClick={() => {
            window.localStorage.setItem(KEY, v);
            onChange(v);
          }}
        >
          {{ diagram: text.viewDiagram, table: text.viewTable, review }[v]}
        </button>
      ))}
    </div>
  );
}

/** Frame of the diagram: fits its width, zooms, drags, and keeps the selected
 * element in sight. `children` draws the diagram at the given scale. */
export function DiagramFrame({
  width,
  selected,
  stale,
  text,
  children,
}: {
  width: number;
  selected: string | null;
  stale: boolean;
  text: ProjectText;
  children: (scale: number) => ReactNode;
}) {
  const frame = useRef<HTMLDivElement>(null);
  const [room, setRoom] = useState(0);
  const [zoom, setZoom] = useState<number | null>(null); // null: fit
  const fit = room ? Math.min(1, Math.max(SMALLEST_READABLE, room / width)) : 1;
  const scale = zoom ?? fit;
  const change = (factor: number) => setZoom(Math.min(RANGE[1], Math.max(RANGE[0], scale * factor)));

  useEffect(() => {
    const element = frame.current;
    if (!element) return;
    const observer = new ResizeObserver(() => setRoom(element.clientWidth));
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  // Moves the frame only, never the page.
  useEffect(() => {
    const element = frame.current;
    const target = element?.querySelector(".element.selected .highlight");
    if (!element || !target) return;
    const box = element.getBoundingClientRect();
    const t = target.getBoundingClientRect();
    if (t.left < box.left || t.right > box.right) element.scrollLeft += t.left + t.width / 2 - (box.left + box.width / 2);
    if (t.top < box.top || t.bottom > box.bottom) element.scrollTop += t.top + t.height / 2 - (box.top + box.height / 2);
  }, [selected, scale]);

  return (
    <div className="diagram-box">
      <div className="zoom" role="group" aria-label={text.zoom}>
        <button type="button" onClick={() => change(1 / STEP)} aria-label={text.zoomOut} title={text.zoomOut}>
          −
        </button>
        <button type="button" onClick={() => setZoom(null)} aria-pressed={zoom === null} title={text.zoomFit}>
          {Math.round(scale * 100)} %
        </button>
        <button type="button" onClick={() => change(STEP)} aria-label={text.zoomIn} title={text.zoomIn}>
          +
        </button>
      </div>
      <div
        ref={frame}
        className={`diagram-frame${stale ? " stale" : ""}`}
        onPointerDown={(e) => {
          // Fingers already scroll; the mouse drags.
          if (e.pointerType !== "mouse" || e.button !== 0) return;
          const element = e.currentTarget;
          const from = { x: e.clientX, y: e.clientY, left: element.scrollLeft, top: element.scrollTop };
          const drag = (m: PointerEvent) => {
            element.scrollLeft = from.left + from.x - m.clientX;
            element.scrollTop = from.top + from.y - m.clientY;
          };
          window.addEventListener("pointermove", drag);
          window.addEventListener("pointerup", () => window.removeEventListener("pointermove", drag), { once: true });
        }}
      >
        {children(scale)}
      </div>
    </div>
  );
}
