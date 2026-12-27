import { useLocation } from "react-router-dom";
import { PageHeader, SectionTitle } from "@/components/ui/basics";
import { LogoutSection } from "@/features/auth/components/LogoutSection";
import { BoxList } from "@/features/boxes/components/BoxList";
import { ModelPicker } from "@/features/chat/components/ModelPicker";
import { PersonList } from "@/features/persons/components/PersonList";

/** Einstellungen. Den Scan-Ordner trägt man in backend/.env ein (README). */
export function SettingsPage() {
  const { hash } = useLocation();
  return (
    <>
      <PageHeader title="Einstellungen" />
      <div className="max-w-3xl space-y-12">
        <section aria-label="Personen">
          <SectionTitle>Personen</SectionTitle>
          <PersonList />
        </section>
        <section aria-label="Kisten">
          <SectionTitle>Kisten</SectionTitle>
          <BoxList />
        </section>
        <section
          aria-label="Sprachmodell"
          // „KI ist aus“ in der Kopfzeile führt hierher
          ref={(section) => {
            if (hash === "#sprachmodell") section?.scrollIntoView({ block: "center" });
          }}
        >
          <SectionTitle>Sprachmodell</SectionTitle>
          <ModelPicker />
        </section>
        <LogoutSection />
      </div>
    </>
  );
}
