import { LogOut } from "lucide-react";
import { SectionTitle } from "@/components/ui/basics";
import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/ui/states";
import { useAuthStatus, useLogout } from "@/features/auth/queries";

/** Abmelden unter „Einstellungen“. Ohne gesetztes Passwort gibt es nichts abzumelden. */
export function LogoutSection() {
  const status = useAuthStatus();
  if (!status.data?.password_set) return null;
  return (
    <section aria-label="Anmeldung">
      <SectionTitle>Anmeldung</SectionTitle>
      <LogoutButton />
    </section>
  );
}

function LogoutButton() {
  const logout = useLogout();
  return (
    <>
      <p className="mb-4 text-muted">Dieses Gerät bleibt nach dem Anmelden 30 Tage angemeldet.</p>
      <Button variant="outline" disabled={logout.isPending} onClick={() => logout.mutate()}>
        <LogOut className="h-4 w-4" aria-hidden="true" />
        Abmelden
      </Button>
      {logout.isError && <ErrorState className="mt-4" title="Abmelden nicht möglich" error={logout.error} />}
    </>
  );
}
