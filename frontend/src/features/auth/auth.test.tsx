import { QueryClient, QueryClientProvider, useQuery } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { api } from "@/lib/apiClient";
import { AuthGate } from "./components/AuthGate";
import { LogoutSection } from "./components/LogoutSection";

/** Unechtes Backend mit einem Passwort. ``null`` heißt: keins gesetzt. */
let password: string | null;
let loggedIn: boolean;

const reply = (status: number, body: unknown) => Promise.resolve(new Response(JSON.stringify(body), { status }));

function backend(path: string, init: RequestInit) {
  if (path === "/api/auth/logout") {
    loggedIn = false;
    return Promise.resolve(new Response(null, { status: 204 }));
  }
  if (path === "/api/auth/login") {
    if (init.body !== JSON.stringify({ password })) {
      return reply(401, { detail: "Das Passwort stimmt nicht.", code: "wrong_password" });
    }
    loggedIn = true;
  }
  if (path.startsWith("/api/auth/")) return reply(200, { password_set: password !== null, logged_in: loggedIn });
  if (password !== null && !loggedIn) return reply(401, { detail: "Bitte anmelden.", code: "login_required" });
  return reply(200, ["Mietvertrag"]);
}

function Documents() {
  const documents = useQuery({ queryKey: ["documents"], queryFn: () => api<string[]>("/documents"), retry: false });
  return (
    <>
      <button onClick={() => void documents.refetch()}>Neu laden</button>
      {documents.data?.map((title) => (
        <p key={title}>{title}</p>
      ))}
      <LogoutSection />
    </>
  );
}

function open() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <AuthGate>
        <Documents />
      </AuthGate>
    </QueryClientProvider>,
  );
  return userEvent.setup();
}

beforeEach(() => {
  password = "erfunden-123";
  loggedIn = false;
  vi.stubGlobal("fetch", vi.fn(backend));
});

it("zeigt die App erst nach dem richtigen Passwort und nach dem Abmelden nicht mehr", async () => {
  const user = open();
  await user.type(await screen.findByLabelText("Passwort"), "falsch");
  await user.click(screen.getByRole("button", { name: "Anmelden" }));
  expect(await screen.findByText("Das Passwort stimmt nicht.")).toBeInTheDocument();
  expect(screen.queryByText("Mietvertrag")).not.toBeInTheDocument();

  await user.clear(screen.getByLabelText("Passwort"));
  await user.type(screen.getByLabelText("Passwort"), "erfunden-123{Enter}");
  expect(await screen.findByText("Mietvertrag")).toBeInTheDocument();

  await user.click(screen.getByRole("button", { name: "Abmelden" }));
  expect(await screen.findByLabelText("Passwort")).toBeInTheDocument();
  expect(screen.queryByText("Mietvertrag")).not.toBeInTheDocument();
});

it("geht zur Anmeldung, wenn die Sitzung mittendrin endet, und danach zurück", async () => {
  loggedIn = true;
  const user = open();
  await screen.findByText("Mietvertrag");
  loggedIn = false;
  await user.click(screen.getByRole("button", { name: "Neu laden" }));
  await user.type(await screen.findByLabelText("Passwort"), "erfunden-123{Enter}");
  expect(await screen.findByText("Mietvertrag")).toBeInTheDocument();
});

it("verlangt ohne gesetztes Passwort nichts und bietet kein Abmelden an", async () => {
  password = null;
  open();
  expect(await screen.findByText("Mietvertrag")).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Abmelden" })).not.toBeInTheDocument();
});
