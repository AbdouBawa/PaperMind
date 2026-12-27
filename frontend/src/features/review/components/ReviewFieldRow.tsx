/**
 * Bausteine der Prüfansicht: Ampelpunkt und die Zeile eines erkannten Felds.
 * Die Bausteine kennen nur die Daten (`wert`, `konfidenz`, `quelle`) und sind
 * damit unabhängig davon, ob Beispiele oder echte KI-Ergebnisse angezeigt werden.
 */

import { Check, Pencil, Undo2, X } from "lucide-react";
import { type KeyboardEvent, forwardRef, useState } from "react";
import { cn } from "@/lib/cn";
import {
  AMPEL_LABEL,
  type Ampel,
  type Decision,
  type ReviewField,
  ampelFor,
  formatConfidence,
} from "@/features/review/review";
import { TypeSelect } from "@/components/ui/TypeSelect";
import { Button, TextInput } from "@/components/ui/basics";

const DOT_CLASS: Record<Ampel, string> = {
  gruen: "bg-ok",
  gelb: "bg-warn",
  rot: "bg-danger",
};

/** Ampelpunkt mit Textalternative, damit die Bedeutung nicht nur an der Farbe hängt. */
export function ConfidenceDot({ ampel, className }: { ampel: Ampel; className?: string }) {
  return (
    <span
      role="img"
      aria-label={`Ampel: ${AMPEL_LABEL[ampel]}`}
      data-ampel={ampel}
      className={cn("inline-block h-2.5 w-2.5 shrink-0 rounded-full", DOT_CLASS[ampel], className)}
    />
  );
}

const DECISION_TEXT: Record<Exclude<Decision["art"], "offen">, string> = {
  uebernommen: "übernommen",
  geaendert: "geändert und übernommen",
  verworfen: "verworfen",
};

interface ReviewFieldRowProps {
  field: ReviewField;
  decision: Decision;
  onDecide: (key: string, decision: Decision) => void;
  /** Feste Auswahl statt freiem Text, z. B. die Dokumenttypen. Andere Werte lassen sich dann nicht speichern. */
  options?: string[];
  /** Wird nach „Übernehmen“ per Enter aufgerufen, um zum nächsten offenen Feld zu springen */
  onAdvance?: (key: string) => void;
}

/**
 * Eine Zeile der Prüfliste. Die Zeile selbst ist fokussierbar:
 * Enter übernimmt, E ändert, Entf verwirft. Tab springt zur nächsten Zeile.
 */
export const ReviewFieldRow = forwardRef<HTMLDivElement, ReviewFieldRowProps>(function ReviewFieldRow(
  { field, decision, onDecide, onAdvance, options },
  ref,
) {
  const ampel = ampelFor(field);
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(field.wert ?? "");
  const decided = decision.art !== "offen";
  const shownValue = decision.art === "geaendert" ? decision.wert : field.wert;

  function accept() {
    if (ampel === "rot") {
      // Ohne Wert gibt es nichts zu übernehmen: stattdessen eintragen
      setEditing(true);
      return;
    }
    onDecide(field.key, { art: "uebernommen" });
    onAdvance?.(field.key);
  }

  function saveDraft() {
    const value = draft.trim();
    if (!value || (options && !options.includes(value))) return;
    onDecide(field.key, value === field.wert ? { art: "uebernommen" } : { art: "geaendert", wert: value });
    setEditing(false);
    onAdvance?.(field.key);
  }

  function onRowKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    // Nur Tasten, die auf der Zeile selbst gedrückt werden (nicht im Eingabefeld oder auf Knöpfen)
    if (event.target !== event.currentTarget || decided) return;
    if (event.key === "Enter") {
      event.preventDefault();
      accept();
    } else if (event.key === "e" || event.key === "E") {
      event.preventDefault();
      setEditing(true);
    } else if (event.key === "Delete" || event.key === "Backspace") {
      event.preventDefault();
      onDecide(field.key, { art: "verworfen" });
      onAdvance?.(field.key);
    }
  }

  return (
    <div
      ref={ref}
      role="group"
      tabIndex={0}
      aria-label={`${field.label}: ${shownValue ?? "kein Wert"}, ${AMPEL_LABEL[ampel]}`}
      aria-keyshortcuts="Enter E Delete"
      data-field={field.key}
      data-decision={decision.art}
      onKeyDown={onRowKeyDown}
      className={cn(
        "grid grid-cols-[auto_minmax(0,1fr)] gap-x-3 gap-y-2.5 border-b border-line px-2 py-4",
        "focus-visible:bg-surface",
        decided && "opacity-70",
      )}
    >
      <ConfidenceDot ampel={ampel} className="mt-1.5" />
      <div className="min-w-0">
        <p className="text-[0.875rem] text-muted">{field.label}</p>
        {editing ? (
          <form
            className="mt-1.5 flex items-center gap-2"
            onSubmit={(event) => {
              event.preventDefault();
              saveDraft();
            }}
          >
            {options ? (
              <TypeSelect
                label={`${field.label} wählen`}
                value={options.includes(draft) ? draft : null}
                options={options}
                onChange={setDraft}
                className="min-w-0 flex-1"
              />
            ) : (
              <TextInput
                autoFocus
                aria-label={`${field.label} ändern`}
                value={draft}
                onChange={(event) => setDraft(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Escape") {
                    event.stopPropagation();
                    setEditing(false);
                  }
                }}
                className="h-9"
              />
            )}
            <Button
              type="submit"
              size="sm"
              variant="primary"
              disabled={!draft.trim() || (options !== undefined && !options.includes(draft.trim()))}
            >
              Speichern
            </Button>
            <Button size="sm" variant="ghost" onClick={() => setEditing(false)}>
              Abbrechen
            </Button>
          </form>
        ) : (
          <p
            className={cn(
              "mt-0.5 break-words text-[1.0625rem] font-medium",
              decision.art === "verworfen" && "line-through",
              !shownValue && "text-faint",
            )}
          >
            {shownValue ?? "nicht erkannt"}
          </p>
        )}
        <p className="mt-0.5 text-[0.8rem] text-faint">
          {ampel === "rot" ? (
            "Kein Wert gefunden"
          ) : (
            <span className="num">{formatConfidence(field.konfidenz)} sicher</span>
          )}
          {field.quelle && ` · ${field.quelle}`}
        </p>
      </div>

      {!editing && (
        <div className="col-start-2 flex flex-wrap items-center gap-1.5">
          {decision.art !== "offen" ? (
            <>
              <span className="text-[0.867rem] text-muted">{DECISION_TEXT[decision.art]}</span>
              <Button size="sm" variant="ghost" tabIndex={-1} onClick={() => onDecide(field.key, { art: "offen" })}>
                <Undo2 className="h-3.5 w-3.5" aria-hidden="true" />
                Zurück
              </Button>
            </>
          ) : (
            <>
              {/* tabIndex -1: Tab springt von Feld zu Feld, die Aktionen liegen auf Enter, E und Entf */}
              {ampel !== "rot" && (
                <Button size="sm" tabIndex={-1} onClick={accept}>
                  <Check className="h-3.5 w-3.5" aria-hidden="true" />
                  Übernehmen
                </Button>
              )}
              <Button size="sm" variant="ghost" tabIndex={-1} onClick={() => setEditing(true)}>
                <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
                {ampel === "rot" ? "Eintragen" : "Ändern"}
              </Button>
              <Button size="sm" variant="ghost" tabIndex={-1} onClick={() => onDecide(field.key, { art: "verworfen" })}>
                <X className="h-3.5 w-3.5" aria-hidden="true" />
                Verwerfen
              </Button>
            </>
          )}
        </div>
      )}
    </div>
  );
});
