import type { ProjectText } from "@/i18n/project";
import { fill } from "@/i18n/project";

import type { Comparison, FieldChange } from "./project-compare";

function Changes({ list, text }: { list: FieldChange[]; text: ProjectText }) {
  if (list.length === 0) return <>–</>;
  const value = (v: string) => text.compareValues[v] ?? v;
  return (
    <ul className="compare-list">
      {list.map((c) => (
        <li key={c.key}>
          {text.compareFields[c.key] ?? c.key} : {value(c.before)} → <strong>{value(c.after)}</strong>
        </li>
      ))}
    </ul>
  );
}

/** Changes since a previous revision, for the screen and the calculation report. */
export function ComparisonTable({ comparison, label, text }: { comparison: Comparison; label: string; text: ProjectText }) {
  const { supply, items } = comparison;
  if (supply.length === 0 && items.length === 0) return <p>{fill(text.compareNone, { label })}</p>;
  const change = { added: text.compareAdded, removed: text.compareRemoved, changed: text.compareChanged };
  return (
    <table className="schedule compare">
      <thead>
        <tr>
          {text.compareHeader.map((h) => (
            <th key={h} scope="col">
              {h}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {supply.length > 0 && (
          <tr>
            <td>{text.compareSupply}</td>
            <td>{text.compareChanged}</td>
            <td>
              <Changes list={supply} text={text} />
            </td>
            <td>–</td>
          </tr>
        )}
        {items.map((i) => (
          <tr key={`${i.kind}:${i.name}`} className={`compare-${i.change}`}>
            <td>
              {i.kind === "board" ? `${text.board} ` : ""}
              {i.name}
            </td>
            <td>{change[i.change]}</td>
            <td>
              <Changes list={i.inputs} text={text} />
            </td>
            <td>
              <Changes list={i.results} text={text} />
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
