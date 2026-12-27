import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { Dropdown } from "./Dropdown";

const OPTIONS = [
  { value: "niedrig", label: "niedrig" },
  { value: "mittel", label: "mittel" },
  { value: "hoch", label: "hoch" },
];

function setup() {
  const onChange = vi.fn();
  render(<Dropdown id="prio" label="Priorität" value="mittel" options={OPTIONS} onChange={onChange} />);
  return { onChange, user: userEvent.setup() };
}

describe("Auswahlmenü", () => {
  it("zeigt den Wert und ist zunächst geschlossen", () => {
    setup();

    expect(screen.getByRole("combobox", { name: "Priorität: mittel" })).toBeInTheDocument();
    expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  });

  it("öffnet per Klick und übernimmt einen Eintrag", async () => {
    const { user, onChange } = setup();

    await user.click(screen.getByRole("combobox"));
    expect(screen.getAllByRole("option")).toHaveLength(3);
    expect(screen.getByRole("option", { name: "mittel" })).toHaveAttribute("aria-selected", "true");
    await user.click(screen.getByRole("option", { name: "hoch" }));

    expect(onChange).toHaveBeenCalledWith("hoch");
    expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  });

  it("lässt sich per Tastatur bedienen: Pfeil öffnet, Pfeil wählt, Enter übernimmt", async () => {
    const { user, onChange } = setup();

    screen.getByRole("combobox").focus();
    await user.keyboard("{ArrowDown}");
    expect(screen.getByRole("listbox")).toBeInTheDocument();
    await user.keyboard("{ArrowDown}{Enter}");

    expect(onChange).toHaveBeenCalledWith("hoch");
  });

  it("schließt mit Escape, ohne etwas zu ändern", async () => {
    const { user, onChange } = setup();

    screen.getByRole("combobox").focus();
    await user.keyboard("{ArrowDown}{Escape}");

    expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
    expect(onChange).not.toHaveBeenCalled();
  });
});
