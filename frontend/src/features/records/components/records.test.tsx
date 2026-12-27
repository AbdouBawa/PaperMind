import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/apiClient";
import { acceptProposals, decideField, undoChange } from "@/features/records/api";
import { ampelFor, formatValue, openFields } from "@/features/records/fields";
import type { DocumentRecord, RecordField } from "@/features/records/types";
import { AcceptAll } from "./AcceptAll";
import { RecordFieldRow } from "./RecordFieldRow";
import { RecordHistory } from "./RecordHistory";
import { SyncNote } from "./SyncNote";

vi.mock("@/features/records/api");

function makeField(changes: Partial<RecordField> = {}): RecordField {
  return {
    key: "absender",
    label: "Absender",
    kind: "text",
    value: null,
    proposal: "Stadtwerk",
    confidence: 0.5,
    reference: "Seite 1",
    source: "ki",
    open: true,
    mirrored: false,
    ...changes,
  };
}

function makeRecord(changes: Partial<DocumentRecord> = {}): DocumentRecord {
  const sync = { automatic: false, protected: false, waiting: 0, error: null };
  return { upload_id: 7, fields: [], person: null, needs_review: false, history: [], sync, ...changes };
}

function show(ui: ReactNode) {
  render(<QueryClientProvider client={new QueryClient()}>{ui}</QueryClientProvider>);
  return userEvent.setup();
}

const showRow = (field: RecordField) =>
  show(<RecordFieldRow uploadId={7} field={field} typeNames={["Rechnung", "Mahnung"]} />);

describe("Datum ändern", () => {
  it("öffnet auch bei einem unlesbaren Datum den Kalender", async () => {
    const user = showRow(makeField({ key: "dokumentdatum", label: "Datum", kind: "date", proposal: "Ende Januar" }));

    await user.click(screen.getByRole("button", { name: "Ändern" }));

    expect(screen.getByRole("button", { name: "Datum ändern: kein Datum gewählt" })).toBeInTheDocument();
  });
});

describe("Alles stimmt", () => {
  it("übernimmt Vorschläge, aber nichts, wo schon ein anderer Wert gilt oder etwas fehlt", async () => {
    vi.mocked(acceptProposals).mockResolvedValue(makeRecord());
    const user = show(
      <AcceptAll
        uploadId={7}
        editing={false}
        fields={[
          makeField(),
          makeField({ key: "betreff", proposal: "Abschlag" }),
          makeField({ key: "typ", kind: "type", value: "Vertrag", proposal: "Rechnung" }),
          makeField({ key: "dokumentdatum", kind: "date", proposal: null }),
          makeField({ key: "zahlungsziel", kind: "date", proposal: "Ende Januar" }),
        ]}
      />,
    );
    expect(screen.getByText(/3 Angaben bleiben offen/)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Alles stimmt" }));
    expect(acceptProposals).toHaveBeenCalledWith(7, { absender: "Stadtwerk", betreff: "Abschlag" });
  });
});

describe("Ampel", () => {
  it("ist rot ohne Wert, gelb bei offener Entscheidung und sonst grün", () => {
    expect(ampelFor(makeField({ proposal: null }))).toBe("rot");
    expect(ampelFor(makeField())).toBe("gelb");
    expect(ampelFor(makeField({ open: false, value: "Stadtwerke" }))).toBe("gruen");
  });

  it("stellt Fehlendes vor Unsicheres", () => {
    const fields = [
      makeField({ key: "a" }),
      makeField({ key: "b", proposal: null }),
      makeField({ key: "c", open: false }),
    ];
    expect(openFields(fields).map((field) => field.key)).toEqual(["b", "a"]);
  });

  it("zeigt Datum und Betrag deutsch", () => {
    expect(formatValue("date", "2027-01-15")).toBe("15.01.2027");
    expect(formatValue("amount", "1234.5")).toBe("1.234,50 €");
  });
});

describe("Angabe", () => {
  it("übernimmt den Vorschlag, verwirft ihn und speichert eine Änderung", async () => {
    vi.mocked(decideField).mockResolvedValue(makeRecord());
    const user = showRow(makeField());
    await user.click(screen.getByRole("button", { name: "Übernehmen" }));
    expect(decideField).toHaveBeenLastCalledWith(7, "absender", "Stadtwerk");
    await user.click(screen.getByRole("button", { name: "Verwerfen" }));
    expect(decideField).toHaveBeenLastCalledWith(7, "absender", null);
    await user.click(screen.getByRole("button", { name: "Ändern" }));
    const input = screen.getByRole("textbox", { name: "Absender ändern" });
    await user.clear(input);
    await user.type(input, "Stadtwerke{Enter}");
    expect(decideField).toHaveBeenLastCalledWith(7, "absender", "Stadtwerke");
  });

  it("lässt beim Typ zwischen eigener Wahl und Vorschlag entscheiden", async () => {
    vi.mocked(decideField).mockResolvedValue(makeRecord());
    const user = showRow(makeField({ key: "typ", kind: "type", value: "Rechnung", proposal: "Mahnung" }));
    await user.click(screen.getByRole("button", { name: "„Rechnung“ behalten" }));
    expect(decideField).toHaveBeenLastCalledWith(7, "typ", "Rechnung");
    expect(screen.queryByRole("button", { name: "Verwerfen" })).not.toBeInTheDocument();
  });

  it("lässt die Eingabe bei einem Fehler offen und nennt den Grund", async () => {
    vi.mocked(decideField).mockRejectedValue(new ApiError("Bitte einen Betrag wie 1.234,56 eingeben.", 422, "x"));
    const user = showRow(makeField({ kind: "amount", proposal: null }));
    await user.click(screen.getByRole("button", { name: "Eintragen" }));
    await user.type(screen.getByRole("textbox"), "viel{Enter}");
    expect(await screen.findByRole("alert")).toHaveTextContent("1.234,56");
    expect(screen.getByRole("textbox")).toHaveValue("viel");
  });
});

it("nimmt eine Änderung zurück und bietet das nur an, wo es geht", async () => {
  vi.mocked(undoChange).mockResolvedValue(makeRecord());
  const change = {
    key: "absender",
    label: "Absender",
    old_value: "A",
    new_value: "B",
    changed_at: "2026-12-27T10:00:00Z",
  };
  const history = [
    { ...change, id: 2, source: "mensch" as const, can_undo: true },
    { ...change, id: 1, source: "ki" as const, can_undo: false },
  ];
  const user = show(<RecordHistory record={makeRecord({ history })} />);
  await user.click(screen.getByText("Verlauf"));
  await user.click(screen.getByRole("button", { name: "Absender zurücknehmen" }));
  expect(vi.mocked(undoChange).mock.lastCall?.[0]).toBe(2);
});

it("sagt, dass eine Änderung auf Paperless wartet", () => {
  const sync = { automatic: false, protected: false, waiting: 1, error: "Paperless ist nicht erreichbar." };
  show(<SyncNote record={makeRecord({ sync })} />);
  expect(screen.getByRole("status")).toHaveTextContent("noch nicht in Paperless");
});
