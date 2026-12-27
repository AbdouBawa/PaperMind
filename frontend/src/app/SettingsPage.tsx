import { PageHeader, SectionTitle } from "@/components/ui/basics";
import { LogoutSection } from "@/features/auth/components/LogoutSection";
import { ModelPicker } from "@/features/chat/components/ModelPicker";
import { PersonList } from "@/features/persons/components/PersonList";

/** Einstellungen. Kisten und Scan-Ordner kommen mit ihren Funktionen dazu (docs/features/). */
export function SettingsPage() {
  return (
    <>
      <PageHeader title="Einstellungen" />
      <div className="max-w-3xl space-y-12">
        <section aria-label="Personen">
          <SectionTitle>Personen</SectionTitle>
          <PersonList />
        </section>
        <section aria-label="Sprachmodell">
          <SectionTitle>Sprachmodell</SectionTitle>
          <ModelPicker />
        </section>
        <LogoutSection />
      </div>
    </>
  );
}
