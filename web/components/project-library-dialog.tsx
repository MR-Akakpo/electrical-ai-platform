"use client";

import { useEffect, useRef, useState } from "react";

import type { Locale } from "@/i18n/messages";
import { fill } from "@/i18n/project";
import { workspaceText } from "@/i18n/workspace";

import { openSaved, readLibrary, removeSaved, saveCopy, type SavedProject } from "./project-library";
import { loads, type ProjectState } from "./project-model";
import type { Header } from "./project-report";

/** The projects kept in this browser. */
export function LibraryDialog({
  state,
  header,
  locale,
  onRename,
  onSwitch,
  onCompare,
  onClose,
}: {
  state: ProjectState;
  header: Header;
  locale: Locale;
  onRename: (name: string) => void;
  onSwitch: () => void;
  onCompare: (project: SavedProject, name: string) => void;
  onClose: () => void;
}) {
  const text = workspaceText[locale];
  const dialog = useRef<HTMLDialogElement>(null);
  const [projects, setProjects] = useState(readLibrary);
  const [removing, setRemoving] = useState<string | null>(null);
  const [full, setFull] = useState(false);
  useEffect(() => dialog.current?.showModal(), []);

  const attempt = (action: () => void) => {
    try {
      action();
      setFull(false);
    } catch {
      setFull(true);
    }
  };
  const date = (iso: string) => {
    const saved = new Date(iso);
    return Number.isNaN(saved.getTime()) ? "" : new Intl.DateTimeFormat(locale, { dateStyle: "medium", timeStyle: "short" }).format(saved);
  };

  return (
    <dialog
      ref={dialog}
      className="library no-print"
      aria-labelledby="library-title"
      onClose={onClose}
      onClick={(e) => e.target === dialog.current && dialog.current.close()}
    >
      <div className="library-body">
        <div className="panel-title">
          <h3 id="library-title">{text.myProjects}</h3>
          <button type="button" onClick={() => dialog.current?.close()}>
            {text.close}
          </button>
        </div>
        {full && (
          <p className="error" role="alert">
            {text.storageFull}
          </p>
        )}
        <div className="library-open">
          <label>
            {`${text.openNow} : ${text.projectName.toLowerCase()}`.replace(" :", locale === "fr" ? "\u00a0:" : ":")}
            <input value={header.project} maxLength={120} placeholder={text.unnamed} onChange={(e) => onRename(e.target.value)} />
          </label>
          <button
            type="button"
            onClick={() =>
              attempt(() => {
                saveCopy(state, header, fill(text.copyName, { name: header.project || text.unnamed }));
                setProjects(readLibrary());
              })
            }
          >
            {text.copy}
          </button>
        </div>
        <h4>{text.others}</h4>
        {projects.length === 0 && <p className="muted">{text.noOthers}</p>}
        <ul>
          {projects.map((p) => {
            const name = p.header.project || text.unnamed;
            return (
              <li key={p.id}>
                <div>
                  <strong>{name}</strong>
                  <span className="muted">
                    {[p.header.reference, fill(text.circuits, { n: loads(p.state).length }, locale), date(p.savedAt)].filter(Boolean).join(" · ")}
                  </span>
                </div>
                {removing === p.id ? (
                  <>
                    <button type="button" onClick={() => setRemoving(null)}>
                      {text.cancel}
                    </button>
                    <button
                      type="button"
                      className="danger"
                      onClick={() =>
                        attempt(() => {
                          removeSaved(p.id);
                          setProjects(readLibrary());
                        })
                      }
                    >
                      {text.confirmRemove}
                    </button>
                  </>
                ) : (
                  <>
                    <button type="button" className="danger" aria-label={`${text.remove}, ${name}`} onClick={() => setRemoving(p.id)}>
                      {text.remove}
                    </button>
                    <button type="button" aria-label={`${text.compareWith}, ${name}`} onClick={() => onCompare(p, name)}>
                      {text.compareWith}
                    </button>
                    <button
                      type="button"
                      className="primary"
                      aria-label={`${text.open}, ${name}`}
                      onClick={() =>
                        attempt(() => {
                          openSaved(p.id);
                          onSwitch();
                        })
                      }
                    >
                      {text.open}
                    </button>
                  </>
                )}
              </li>
            );
          })}
        </ul>
        <p className="muted">{text.storageHint}</p>
      </div>
    </dialog>
  );
}
