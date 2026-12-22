/** Line icons of the interface, 24 × 24, drawn in the text colour. */
const PATHS = {
  other: "M9 3v5M15 3v5M6 8h12v3a6 6 0 0 1-12 0zM12 17v4",
  motor: "M4 8h12v9H4zM16 11h3v3h-3M7 8V5h6v3M3 20h14M7.5 11v3M10 11v3M12.5 11v3",
  heating: "M5 7h14v11H5zM9 7v11M12 7v11M15 7v11M7 18v3M17 18v3M9 2.5c-1 1 1 1.5 0 2.5M14 2.5c-1 1 1 1.5 0 2.5",
  cooking: "M4 4h16v16H4zM8.5 11a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5zM15.5 11a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM4 14h16M8 17h.01M12 17h.01M16 17h.01",
  sockets: "M4 4h16v16H4zM12 17a5 5 0 1 0 0-10 5 5 0 0 0 0 10zM10 12.5h.01M14 12.5h.01M12 9.5h.01",
  lighting: "M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5.9 1.2.9 2.1h5.2c0-.9.3-1.6.9-2.1A6 6 0 0 0 12 3z",
  unknown: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .8-1 1.7M12 16.5h.01",
  conduit: "M3 9h18M3 15h18M3 9v6M21 9v6M1 12h2M21 12h2",
  surface: "M4 3v18M4 7l-2 2M4 12l-2 2M4 17l-2 2M12 3v18M8 8h8M8 16h8",
  tray: "M3 8v7h18V8M7 15v-1M12 15v-1M17 15v-1M8 11.5a1.5 1.5 0 1 0 0-.01M13 11.5a1.5 1.5 0 1 0 0-.01",
  buried: "M2 7h20M5 7l-2 3M11 7l-2 3M17 7l-2 3M12 19a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM12 16h.01",
  insulated_wall: "M4 3v18M20 3v18M8 5c5 0 5 3.5 0 3.5s-5 3.5 0 3.5 5 3.5 0 3.5M16 12h.01M16 7h.01M16 17h.01",
  grid: "M12 3v18M6 7h12M7.5 11h9M6 7v2M18 7v2M9 21h6",
  transformer: "M12 12.5a5 5 0 1 0 0-10 5 5 0 0 0 0 10zM12 21.5a5 5 0 1 0 0-10 5 5 0 0 0 0 10z",
  known: "M13 2 5 13h6l-1 9 8-12h-6z",
  circuit: "M13 2 5 13h6l-1 9 8-12h-6z",
  solar: "M4 13h16l2 8H2zM12 13v8M8 13l-1 8M16 13l1 8M3 17h18M12 9a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM6 4.5l1 .8M18 4.5l-1 .8",
  project: "M12 2v5M3 7h18M6 7v5M12 7v5M18 7v5M4 12h4v4H4zM10 12h4v4h-4zM16 12h4v4h-4zM6 16v5M12 16v5M18 16v5",
  tools: "M5 3h14v18H5zM8 6h8v3H8zM8.5 13h.01M12 13h.01M15.5 13h.01M8.5 17h.01M12 17h.01M15.5 17h.01",
  sun: "M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M5 19l2-2M17 7l2-2",
  search: "M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14zM16 16l5 5",
  arrow: "M4 12h16M14 6l6 6-6 6",
} as const;

export type IconName = keyof typeof PATHS;

export function Icon({ name, size = 24 }: { name: string; size?: number }) {
  const path = PATHS[name as IconName];
  if (!path) return null;
  return (
    <svg className="icon" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.7} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={path} />
    </svg>
  );
}
