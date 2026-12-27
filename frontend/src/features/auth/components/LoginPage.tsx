import { useState } from "react";
import { PageHeader } from "@/components/ui/basics";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ErrorState } from "@/components/ui/states";
import { useLogin } from "@/features/auth/queries";

export function LoginPage() {
  const [password, setPassword] = useState("");
  const login = useLogin();
  return (
    <div className="on-ground min-h-screen px-3 pb-10 pt-10 sm:px-6 md:pt-20">
      <div className="mx-auto w-full max-w-md">
        <p className="mb-4 px-1 font-serif text-[1.625rem] font-medium leading-none text-onbg">PaperMind</p>
        <main className="card-sheet tone-mint px-5 py-7 text-ink [--pm-focus:#14231a] sm:px-8">
          <PageHeader title="Anmelden" />
          <form
            onSubmit={(event) => {
              event.preventDefault();
              if (password) login.mutate(password);
            }}
          >
            <Label htmlFor="password">Passwort</Label>
            <Input
              id="password"
              type="password"
              autoComplete="current-password"
              autoFocus
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
            {login.isError && <ErrorState className="mt-4" title="Anmelden nicht möglich" error={login.error} />}
            <Button type="submit" className="mt-5 w-full" disabled={!password || login.isPending}>
              Anmelden
            </Button>
          </form>
        </main>
      </div>
    </div>
  );
}
