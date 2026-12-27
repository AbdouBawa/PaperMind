import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { DatePicker } from "./DatePicker";

function setup(props: { value?: string; min?: string; max?: string } = {}) {
  const onChange = vi.fn();
  render(
    <DatePicker
      id="d"
      label="Datum von"
      value={props.value ?? "2026-03-14"}
      min={props.min}
      max={props.max}
      onChange={onChange}
    />,
  );
  return { onChange, user: userEvent.setup() };
}

describe("Datumsauswahl", () => {
  it("zeigt das Datum deutsch und ist zunächst geschlossen", () => {
    setup();

    expect(screen.getByRole("button", { name: /Datum von: Samstag, 14\. März 2026/ })).toHaveTextContent("14.03.2026");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("wählt einen Tag per Klick und gibt ihn als ISO-Datum zurück", async () => {
    const { user, onChange } = setup();

    await user.click(screen.getByRole("button", { name: /Datum von/ }));
    await user.click(screen.getByRole("button", { name: /, 20\. März 2026/ }));

    expect(onChange).toHaveBeenCalledWith("2026-03-20");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("blättert den Monat weiter, ohne zu schließen", async () => {
    const { user } = setup();

    await user.click(screen.getByRole("button", { name: /Datum von/ }));
    await user.click(screen.getByRole("button", { name: "Nächster Monat" }));

    expect(screen.getByRole("combobox", { name: "Monat: April" })).toBeInTheDocument();
    expect(screen.getByRole("dialog")).toBeInTheDocument();
  });

  it("springt über die Jahresauswahl direkt in ein anderes Jahr", async () => {
    const { user, onChange } = setup();

    await user.click(screen.getByRole("button", { name: /Datum von/ }));
    await user.click(screen.getByRole("combobox", { name: "Jahr: 2026" }));
    await user.click(screen.getByRole("option", { name: "2024" }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /, 20\. März 2024/ }));

    expect(onChange).toHaveBeenCalledWith("2024-03-20");
  });

  it("bewegt sich per Pfeiltaste und wählt mit Enter", async () => {
    const { user, onChange } = setup();

    await user.click(screen.getByRole("button", { name: /Datum von/ }));
    await user.keyboard("{ArrowRight}{ArrowDown}{Enter}");

    expect(onChange).toHaveBeenCalledWith("2026-03-22");
  });

  it("sperrt Tage außerhalb von min und max", async () => {
    const { user, onChange } = setup({ min: "2026-03-10", max: "2026-03-20" });

    await user.click(screen.getByRole("button", { name: /Datum von/ }));

    expect(screen.getByRole("button", { name: /, 9\. März 2026/ })).toBeDisabled();
    expect(screen.getByRole("button", { name: /, 21\. März 2026/ })).toBeDisabled();
    await user.click(screen.getByRole("button", { name: /, 9\. März 2026/ }));
    expect(onChange).not.toHaveBeenCalled();
  });

  it("löscht das Datum und schließt mit Escape", async () => {
    const { user, onChange } = setup();

    await user.click(screen.getByRole("button", { name: /Datum von/ }));
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Datum von/ }));
    await user.click(screen.getByRole("button", { name: "Löschen" }));
    expect(onChange).toHaveBeenCalledWith("");
  });
});
