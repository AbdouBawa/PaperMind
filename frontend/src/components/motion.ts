/** Hilfen für die Bewegung der Oberfläche (Klassen stehen in index.css). */

import { type CSSProperties, useEffect, useState } from "react";

/** Länger als die längste Staffelung (7 × 30 ms + 180 ms), danach ist das Einblenden vorbei. */
const INTRO_MS = 500;

/**
 * Wahr, solange eine Liste zum ersten Mal erscheint, und nach 500 ms für immer falsch.
 * So blendet nur der erste Aufbau ein. Blättern, Filtern und Größenwechsel spielen nichts
 * erneut ab, und die Klasse bleibt nicht an den Zeilen hängen.
 */
export function useIntroOnce(ready = true): boolean {
  const [done, setDone] = useState(false);
  useEffect(() => {
    if (!ready || done) return;
    const timer = setTimeout(() => setDone(true), INTRO_MS);
    return () => clearTimeout(timer);
  }, [ready, done]);
  return ready && !done;
}

/** Die Klasse stagger-in liest den Staffelindex aus der CSS-Variable --i. */
type StaggerStyle = CSSProperties & { "--i": number };

/** Klasse und Staffelindex für eine einblendende Listenzeile. */
export function staggerProps(intro: boolean, index: number): { className?: string; style?: StaggerStyle } {
  return intro ? { className: "stagger-in", style: { "--i": index } } : {};
}
