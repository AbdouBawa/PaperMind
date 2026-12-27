import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import type { UploadItem } from "@/features/uploads/uploadItems";
import { UploadRow } from "./UploadRow";

const OPTIONS = ["Rechnung", "Vertrag", "Sonstiges"];

function makeItem(changes: Partial<UploadItem> = {}): UploadItem {
  return {
    key: "rechnung.pdf|2048|1",
    file: new File([new Uint8Array(2048)], "rechnung.pdf"),
    documentType: "Sonstiges",
    phase: "bereit",
    progress: 0,
    ...changes,
  };
}

function setup(item: UploadItem) {
  const handlers = { onTypeChange: vi.fn(), onRemove: vi.fn(), onRetry: vi.fn() };
  render(
    <MemoryRouter>
      <ul>
        <UploadRow item={item} typeOptions={OPTIONS} {...handlers} />
      </ul>
    </MemoryRouter>,
  );
  return { ...handlers, user: userEvent.setup() };
}

describe("Upload-Zeile", () => {
  it("zeigt Dateiname und Größe, den Typ bestimmt ohne Wahl die KI", async () => {
    const { user, onTypeChange } = setup(makeItem({ documentType: null }));

    expect(screen.getByText("rechnung.pdf")).toBeInTheDocument();
    expect(screen.getByText("2,0 KB")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Typ für rechnung.pdf: KI entscheidet" })).toBeEnabled();
    expect(onTypeChange).not.toHaveBeenCalled();
    await user.click(screen.getByRole("button", { name: /Typ für rechnung.pdf/ }));
    await user.click(screen.getByRole("option", { name: "KI entscheidet" }));
    expect(onTypeChange).toHaveBeenCalledWith("rechnung.pdf|2048|1", null);
  });

  it("sagt, wenn es die Datei schon gibt oder Paperless aus ist", () => {
    setup(makeItem({ phase: "verarbeitung", duplicate: true, waitingReason: "Paperless ist nicht erreichbar." }));

    expect(screen.getByText(/Schon vorhanden/)).toBeInTheDocument();
    expect(screen.getByText(/Paperless ist nicht erreichbar. Die Datei ist gesichert/)).toBeInTheDocument();
  });

  it("meldet die Typ-Auswahl mit dem Schlüssel der Datei", async () => {
    const { user, onTypeChange } = setup(makeItem());

    await user.click(screen.getByRole("button", { name: /Typ für rechnung.pdf/ }));
    await user.click(screen.getByRole("option", { name: "Rechnung" }));

    expect(onTypeChange).toHaveBeenCalledWith("rechnung.pdf|2048|1", "Rechnung");
  });

  it("entfernt die Datei über den Entfernen-Knopf", async () => {
    const { user, onRemove } = setup(makeItem());

    await user.click(screen.getByRole("button", { name: "rechnung.pdf entfernen" }));

    expect(onRemove).toHaveBeenCalledWith("rechnung.pdf|2048|1");
  });

  it("zeigt während der Übertragung den Fortschritt und sperrt Typ und Entfernen", () => {
    setup(makeItem({ phase: "laedt", progress: 0.42 }));

    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "42");
    expect(screen.getByRole("button", { name: /Typ für rechnung.pdf/ })).toBeDisabled();
    expect(screen.getByRole("button", { name: "rechnung.pdf entfernen" })).toBeDisabled();
  });

  it("zeigt nach der Übertragung den Importstatus", () => {
    setup(makeItem({ phase: "verarbeitung", progress: 1, uploadId: 3 }));

    expect(screen.getByText("wird verarbeitet")).toBeInTheDocument();
  });

  it("verlinkt nach dem Import auf das Dokument", () => {
    setup(makeItem({ phase: "fertig", progress: 1, uploadId: 3, documentId: 17 }));

    expect(screen.getByText("fertig")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Dokument öffnen" })).toHaveAttribute("href", "/dokumente/17");
  });

  it("zeigt im Fehlerfall die Meldung und bietet „Erneut versuchen“ an", async () => {
    const { user, onRetry } = setup(
      makeItem({ phase: "fehler", error: "Paperless ist nicht erreichbar. Läuft der Dienst?" }),
    );

    expect(screen.getByText("Paperless ist nicht erreichbar. Läuft der Dienst?")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Erneut versuchen" }));

    expect(onRetry).toHaveBeenCalledWith("rechnung.pdf|2048|1");
  });
});
