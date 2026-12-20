import { useCallback, useState } from "react";

type History<T> = { past: T[]; present: T; future: T[]; at: number; group: string | null };

const LIMIT = 100;
const BURST_MS = 1000; // keystrokes closer than this form one step

/** State with undo and redo. Changes of the same group (typing in the fields
 * of one element) that follow each other within a second form a single step;
 * any other change is a step of its own. */
export function useHistory<T>(initial: () => T) {
  const [history, setHistory] = useState<History<T>>(() => ({ past: [], present: initial(), future: [], at: 0, group: null }));

  const set = useCallback((update: T | ((state: T) => T), group: string | null = null) => {
    const now = Date.now();
    setHistory((h) => {
      const next = typeof update === "function" ? (update as (state: T) => T)(h.present) : update;
      if (next === h.present) return h;
      const burst = group !== null && group === h.group && now - h.at < BURST_MS && h.past.length > 0;
      return {
        past: burst ? h.past : [...h.past.slice(-(LIMIT - 1)), h.present],
        present: next,
        future: [],
        at: now,
        group,
      };
    });
  }, []);

  const undo = useCallback(() => {
    setHistory((h) =>
      h.past.length ? { past: h.past.slice(0, -1), present: h.past[h.past.length - 1], future: [h.present, ...h.future], at: 0, group: null } : h,
    );
  }, []);

  const redo = useCallback(() => {
    setHistory((h) =>
      h.future.length ? { past: [...h.past, h.present], present: h.future[0], future: h.future.slice(1), at: 0, group: null } : h,
    );
  }, []);

  return {
    state: history.present,
    set,
    undo,
    redo,
    canUndo: history.past.length > 0,
    canRedo: history.future.length > 0,
  };
}
