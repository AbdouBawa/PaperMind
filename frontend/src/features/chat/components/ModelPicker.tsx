import { Eject } from "lucide-react";
import { Dropdown } from "@/components/ui/Dropdown";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { LoadingState } from "@/components/ui/states";
import { useEjectModels, useModels, useSetModel } from "@/features/chat/queries";
import { ModelsUnavailable } from "./ModelsUnavailable";

/**
 * Wählt das Chat-Modell (gilt für Chat und Auswertung, bis das Backend neu startet) und wirft Modelle aus.
 * Ein noch nicht geladenes Modell lädt das Backend mit festem Kontext und wirft das bisherige aus. Das dauert.
 */
export function ModelPicker() {
  const models = useModels();
  const change = useSetModel();
  const eject = useEjectModels();
  if (models.isPending) return <LoadingState label="Modelle werden geladen" />;
  if (models.isError) return <ModelsUnavailable error={models.error} onRetry={() => void models.refetch()} />;
  const { current, available } = models.data;
  // Das aktuelle Modell steht immer in der Liste, auch wenn LM Studio es nicht (mehr) führt
  const options = available.some((entry) => entry.name === current)
    ? available
    : [{ name: current, loaded: false }, ...available];
  const busy = change.isPending || eject.isPending;
  const currentLoaded = options.find((entry) => entry.name === current)?.loaded ?? false;
  const error = change.error ?? eject.error;
  return (
    <div className="mb-5 max-w-3xl">
      <label htmlFor="model-select" className="mb-1.5 block text-[0.933rem] text-muted">
        Modell für Chat und Auswertung
      </label>
      <div className="flex items-center gap-2">
        <Dropdown
          id="model-select"
          label="Modell"
          className="min-w-0 flex-1"
          value={current}
          disabled={busy}
          options={options.map((entry) => ({
            value: entry.name,
            label: entry.loaded ? entry.name : `${entry.name} (nicht geladen)`,
          }))}
          onChange={(name) => {
            eject.reset();
            change.mutate(name);
          }}
        />
        <Button
          type="button"
          variant="ghost"
          disabled={busy}
          title="Gibt den Arbeitsspeicher frei (Chat- und Lese-Modell)"
          onClick={() => {
            change.reset();
            eject.mutate();
          }}
        >
          <Eject className="h-4 w-4" aria-hidden="true" />
          <span className="hidden sm:inline">Modell auswerfen</span>
          <span className="sm:hidden">Auswerfen</span>
        </Button>
      </div>
      {change.isPending && (
        <p className="mt-1.5 text-[0.867rem] text-muted">Lädt das Modell, das kann eine Minute dauern …</p>
      )}
      {eject.isPending && <p className="mt-1.5 text-[0.867rem] text-muted">Wirft die Modelle aus …</p>}
      {error && <Alert className="mt-3">{error instanceof Error ? error.message : "Das hat nicht geklappt."}</Alert>}
      {!busy && !currentLoaded && (
        <p className="mt-1.5 text-[0.867rem] text-muted">
          „{current}“ ist nicht geladen.{" "}
          <Button
            variant="link"
            size="inline"
            onClick={() => {
              eject.reset();
              change.mutate(current);
            }}
          >
            Jetzt laden
          </Button>{" "}
          (mit dem richtigen Kontext). Sonst lädt LM Studio es womöglich selbst, mit seinem eigenen Kontext.
        </p>
      )}
      <p className="mt-1.5 text-[0.867rem] text-muted">
        Beim Beenden der App (npm stop) und nach längerem Leerlauf werden die Modelle automatisch ausgeworfen. Der Knopf
        macht es sofort. Die Wahl gilt bis zum Neustart des Backends.
      </p>
    </div>
  );
}
