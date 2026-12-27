import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, useLocation } from "react-router-dom";
import { expect, it, vi } from "vitest";
import { getDocumentTypes, getDocuments } from "./api";
import { DocumentsPage } from "./DocumentsPage";

vi.mock("./api");

function Address() {
  return <output data-testid="adresse">{useLocation().search}</output>;
}

it("übernimmt die Suche in die Adresse, springt auf Seite 1 und behält andere Filter", async () => {
  vi.mocked(getDocumentTypes).mockResolvedValue({ default_type: "Sonstiges", types: [] });
  vi.mocked(getDocuments).mockResolvedValue({ count: 0, page: 1, page_size: 20, results: [] });
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={["/dokumente?typ=Rechnung&seite=3"]}>
        <DocumentsPage />
        <Address />
      </MemoryRouter>
    </QueryClientProvider>,
  );
  const address = screen.getByTestId("adresse");
  expect(address).toHaveTextContent("?typ=Rechnung&seite=3");
  await userEvent.type(screen.getByRole("searchbox"), "wohn");
  await waitFor(() => expect(address).toHaveTextContent("?typ=Rechnung&q=wohn"));
  // Der Abruf folgt erst nach dem Zeichnen mit der neuen Adresse
  await waitFor(() =>
    expect(vi.mocked(getDocuments).mock.lastCall?.[0]).toMatchObject({ q: "wohn", type: "Rechnung", page: 1 }),
  );
});
