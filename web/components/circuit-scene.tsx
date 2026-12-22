import type { CSSProperties } from "react";

import { Icon } from "@/components/icons";

/** Conductor colours of IEC 60445, named after the CSS variables that hold them. */
const LIVE = { single: ["brown", "blue"], three: ["brown", "black", "grey", "blue"] };

export type Scene = {
  three: boolean;
  section: number;
  breaker: string; // as printed on the device: "C16"
  capacity: string; // figure in the rectangle, empty when unknown
  cable: string;
  under: string;
  receiver: string;
  load: string;
  labels: { breaker: string; load: string };
};

/** The circuit as it will be built: breaker, cable with its conductors, appliance. */
export function CircuitScene({ scene, stale = false }: { scene: Scene | null; stale?: boolean }) {
  const colours = [...(scene?.three ? LIVE.three : LIVE.single), "earth"];
  // The sheath grows with the section, without following it to scale.
  const thickness = 26 + 7 * Math.log2((scene?.section ?? 2.5) / 1.5 + 1);
  const ends = colours.map((c) => <i key={c} className={`wire-${c}`} />);
  return (
    <div className={stale || !scene ? "scene stale" : "scene"} style={{ "--sheath": `${Math.round(thickness)}px` } as CSSProperties}>
      <figure className="scene-node">
        <svg viewBox="0 0 64 104" className="scene-breaker" aria-hidden="true">
          <rect x="6" y="2" width="52" height="100" rx="4" className="case" />
          <path d="M6 24h52M6 80h52" className="edge" />
          <circle cx="32" cy="13" r="5.5" className="screw" />
          <circle cx="32" cy="91" r="5.5" className="screw" />
          <rect x="22" y="29" width="20" height="17" rx="2" className="slot" />
          <rect x="24" y="30" width="16" height="8" rx="1.5" className="lever" />
          <text x="32" y="60" textAnchor="middle" className="mark">
            {scene?.breaker ?? "–"}
          </text>
          <rect x="16" y="65" width="32" height="11" rx="1" className="rating" />
          <text x="32" y="73.5" textAnchor="middle" className="small">
            {scene?.capacity || "?"}
          </text>
        </svg>
        <figcaption>{scene?.labels.breaker ?? "–"}</figcaption>
      </figure>
      <div className="scene-cable">
        <strong>{scene?.cable ?? "–"}</strong>
        <div className="scene-run" aria-hidden="true">
          <span className="scene-ends">{ends}</span>
          <span className="scene-sheath" />
          <span className="scene-ends">{ends}</span>
        </div>
        <span>{scene?.under ?? "–"}</span>
      </div>
      <figure className="scene-node">
        <div className="scene-load">
          <Icon name={scene?.receiver ?? "other"} size={44} />
        </div>
        <figcaption>{scene?.labels.load ?? "–"}</figcaption>
      </figure>
    </div>
  );
}
