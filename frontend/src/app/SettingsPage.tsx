import { PageHeader, SectionTitle } from "@/components/ui/basics";
import { ModelPicker } from "@/features/chat/components/ModelPicker";

/** Einstellungen. Personen, Kisten und Scan-Ordner kommen mit ihren Funktionen dazu (docs/features/). */
export function SettingsPage() {
  return (
    <>
      <PageHeader title="Einstellungen" />
      <section aria-label="Sprachmodell">
        <SectionTitle>Sprachmodell</SectionTitle>
        <ModelPicker />
      </section>
    </>
  );
}
