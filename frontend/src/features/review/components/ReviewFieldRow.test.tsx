import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { type Decision, OPEN, type ReviewField, ampelFor, sortByAttention } from "@/features/review/review";
import { ConfidenceDot, ReviewFieldRow } from "./ReviewFieldRow";

function makeField(changes: Partial<ReviewField> = {}): ReviewField {
  return { key: "betrag", label: "Betrag", wert: "84,30 EUR", konfidenz: 0.62, quelle: "Seite 1", ...changes };
}

function setup(field: ReviewField, decision: Decision = OPEN) {
  const onDecide = vi.fn();
  const onAdvance = vi.fn();
  render(<ReviewFieldRow field={field} decision={decision} onDecide={onDecide} onAdvance={onAdvance} />);
  return { onDecide, onAdvance, user: userEvent.setup(), row: screen.getByRole("group") };
}

describe("Ampel der Prüfansicht", () => {
  it("ist grün bei hoher Sicherheit, gelb bei niedriger und rot ohne Wert", () => {
    expect(ampelFor({ wert: "Rechnung", konfidenz: 0.97 })).toBe("gruen");
    expect(ampelFor({ wert: "Rechnung", konfidenz: 0.85 })).toBe("gruen");
    expect(ampelFor({ wert: "84,30 EUR", konfidenz: 0.84 })).toBe("gelb");
    expect(ampelFor({ wert: null, konfidenz: 0.99 })).toBe("rot");
    expect(ampelFor({ wert: "   ", konfidenz: 0.99 })).toBe("rot");
  });

  it("sortiert fehlende und unsichere Felder nach oben", () => {
    const fields = [
      makeField({ key: "sicher", konfidenz: 0.95 }),
      makeField({ key: "unsicher", konfidenz: 0.6 }),
      makeField({ key: "fehlt", wert: null, konfidenz: 0 }),
    ];

    expect(sortByAttention(fields).map((field) => field.key)).toEqual(["fehlt", "unsicher", "sicher"]);
  });

  it("zeigt den Punkt in der passenden Farbe und mit Textalternative", () => {
    const { rerender } = render(<ConfidenceDot ampel="gruen" />);
    expect(screen.getByRole("img", { name: "Ampel: sicher" })).toHaveClass("bg-ok");

    rerender(<ConfidenceDot ampel="gelb" />);
    expect(screen.getByRole("img", { name: "Ampel: unsicher" })).toHaveClass("bg-warn");

    rerender(<ConfidenceDot ampel="rot" />);
    expect(screen.getByRole("img", { name: "Ampel: fehlt" })).toHaveClass("bg-danger");
  });
});

describe("Feld der Prüfansicht", () => {
  it("zeigt Wert, Sicherheit und Quelle", () => {
    setup(makeField());

    expect(screen.getByText("84,30 EUR")).toBeInTheDocument();
    expect(screen.getByText("62 % sicher")).toBeInTheDocument();
    expect(screen.getByText(/Seite 1/)).toBeInTheDocument();
    expect(screen.getByRole("img", { name: "Ampel: unsicher" })).toBeInTheDocument();
  });

  it("übernimmt per Enter auf der Zeile und springt weiter", async () => {
    const { user, onDecide, onAdvance, row } = setup(makeField());
    row.focus();

    await user.keyboard("{Enter}");

    expect(onDecide).toHaveBeenCalledWith("betrag", { art: "uebernommen" });
    expect(onAdvance).toHaveBeenCalledWith("betrag");
  });

  it("verwirft per Knopf", async () => {
    const { user, onDecide } = setup(makeField());

    await user.click(screen.getByRole("button", { name: "Verwerfen" }));

    expect(onDecide).toHaveBeenCalledWith("betrag", { art: "verworfen" });
  });

  it("speichert einen geänderten Wert", async () => {
    const { user, onDecide } = setup(makeField());

    await user.click(screen.getByRole("button", { name: "Ändern" }));
    const input = screen.getByRole("textbox", { name: "Betrag ändern" });
    await user.clear(input);
    await user.type(input, "48,30 EUR{Enter}");

    expect(onDecide).toHaveBeenCalledWith("betrag", { art: "geaendert", wert: "48,30 EUR" });
  });

  it("bietet bei fehlendem Wert „Eintragen“ statt „Übernehmen“ an", () => {
    setup(makeField({ wert: null, konfidenz: 0, quelle: null }));

    expect(screen.getByText("nicht erkannt")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Eintragen" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Übernehmen" })).not.toBeInTheDocument();
  });

  it("zeigt eine getroffene Entscheidung und lässt sie zurücknehmen", async () => {
    const { user, onDecide } = setup(makeField(), { art: "uebernommen" });

    expect(screen.getByText("übernommen")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Zurück" }));

    expect(onDecide).toHaveBeenCalledWith("betrag", { art: "offen" });
  });

  it("nimmt die Aktionsknöpfe aus der Tab-Reihenfolge, damit Tab von Feld zu Feld springt", () => {
    setup(makeField());

    expect(screen.getByRole("group")).toHaveAttribute("tabindex", "0");
    expect(screen.getByRole("button", { name: "Übernehmen" })).toHaveAttribute("tabindex", "-1");
  });
});

describe("Feste Auswahl in der Prüfansicht", () => {
  it("bietet beim Dokumenttyp eine Auswahl statt freiem Text an", async () => {
    const onDecide = vi.fn();
    const field = makeField({ key: "typ", label: "Dokumenttyp", wert: "Vertrag", konfidenz: 0.5 });
    render(<ReviewFieldRow field={field} decision={OPEN} onDecide={onDecide} options={["Vertrag", "Rechnung"]} />);
    const user = userEvent.setup();

    await user.click(screen.getByRole("button", { name: /Ändern/ }));
    expect(screen.queryByRole("textbox", { name: "Dokumenttyp ändern" })).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Dokumenttyp wählen: Vertrag" }));
    await user.click(screen.getByRole("option", { name: /Rechnung/ }));
    await user.click(screen.getByRole("button", { name: "Speichern" }));

    expect(onDecide).toHaveBeenCalledWith("typ", { art: "geaendert", wert: "Rechnung" });
  });
});
