import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { TypeSelect } from "./TypeSelect";

const OPTIONS = ["Rechnung", "Vertrag", "Kündigung", "Sonstiges"];

function setup(value: string | null = "Sonstiges") {
  const onChange = vi.fn();
  render(<TypeSelect label="Typ für test.pdf" value={value} options={OPTIONS} onChange={onChange} />);
  return { onChange, user: userEvent.setup() };
}

describe("Typ-Auswahl", () => {
  it("zeigt den gewählten Typ und ist zunächst geschlossen", () => {
    setup();

    expect(screen.getByRole("button", { name: "Typ für test.pdf: Sonstiges" })).toBeInTheDocument();
    expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  });

  it("öffnet die Liste mit allen Typen und markiert den aktuellen", async () => {
    const { user } = setup();

    await user.click(screen.getByRole("button"));

    expect(screen.getAllByRole("option")).toHaveLength(4);
    expect(screen.getByRole("option", { name: "Sonstiges" })).toHaveAttribute("aria-selected", "true");
    expect(screen.getByRole("combobox", { name: "Typ suchen" })).toHaveFocus();
  });

  it("filtert über das Suchfeld, auch ohne Umlaute", async () => {
    const { user } = setup();
    await user.click(screen.getByRole("button"));

    await user.type(screen.getByRole("combobox"), "kund");

    expect(screen.getAllByRole("option").map((option) => option.textContent)).toEqual(["Kündigung"]);
  });

  it("meldet, wenn die Suche nichts findet", async () => {
    const { user } = setup();
    await user.click(screen.getByRole("button"));

    await user.type(screen.getByRole("combobox"), "xyz");

    expect(screen.getByText("Kein Typ gefunden")).toBeInTheDocument();
  });

  it("übernimmt die Auswahl per Klick und schließt", async () => {
    const { user, onChange } = setup();
    await user.click(screen.getByRole("button"));

    await user.click(screen.getByRole("option", { name: "Vertrag" }));

    expect(onChange).toHaveBeenCalledWith("Vertrag");
    expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  });

  it("lässt sich komplett mit der Tastatur bedienen", async () => {
    const { user, onChange } = setup("Rechnung");
    screen.getByRole("button").focus();

    await user.keyboard("{ArrowDown}"); // öffnet
    await user.keyboard("{ArrowDown}{ArrowDown}"); // Rechnung → Vertrag → Kündigung
    await user.keyboard("{Enter}");

    expect(onChange).toHaveBeenCalledWith("Kündigung");
    expect(screen.getByRole("button")).toHaveFocus();
  });

  it("schließt mit Escape, ohne etwas zu ändern", async () => {
    const { user, onChange } = setup();
    await user.click(screen.getByRole("button"));

    await user.keyboard("{Escape}");

    expect(onChange).not.toHaveBeenCalled();
    expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  });

  it("zeigt einen Platzhalter, solange nichts gewählt ist", () => {
    setup(null);

    expect(screen.getByRole("button", { name: "Typ für test.pdf: nicht gewählt" })).toHaveTextContent("Typ wählen");
  });
});
