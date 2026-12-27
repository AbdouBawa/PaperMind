import { Copy, Download, ExternalLink, RefreshCw } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogFooter } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { CALENDAR_DOWNLOAD_URL } from "@/features/calendar/api";
import { useFeed, useRenewFeed } from "@/features/calendar/queries";

/** Abo-Link, Anleitung, Download und neuer Link. Aufbau nach dem Export der Lernplattform. */
export function ExportDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const feed = useFeed(open);
  return (
    <Dialog open={open} onOpenChange={(next) => !next && onClose()}>
      <DialogContent
        title="Kalender exportieren"
        description="Mit dem Abo-Link kommen Änderungen von selbst in deinen Kalender, die Datei ist eine einmalige Kopie."
      >
        {feed.isPending ? (
          <LoadingState label="Link wird geladen" className="py-4" />
        ) : feed.isError ? (
          <ErrorState
            title="Der Link konnte nicht geladen werden"
            error={feed.error}
            onRetry={() => void feed.refetch()}
          />
        ) : (
          <FeedLink link={`${window.location.origin}${feed.data.path}`} />
        )}
        <DialogFooter>
          <Button asChild variant="outline">
            <a href={CALENDAR_DOWNLOAD_URL} download="papermind.ics">
              <Download className="h-4 w-4" aria-hidden="true" />
              Herunterladen (.ics)
            </a>
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function FeedLink({ link }: { link: string }) {
  const [copied, setCopied] = useState<"ja" | "nein" | null>(null);
  async function copy() {
    try {
      // Ohne HTTPS gibt es die Zwischenablage in manchen Browsern nicht, dann wirft schon der Zugriff
      await navigator.clipboard.writeText(link);
      setCopied("ja");
    } catch {
      setCopied("nein");
    }
  }
  return (
    <div className="flex flex-col gap-4">
      <div>
        <Label htmlFor="abo-link">Abo-Link</Label>
        <div className="flex gap-2">
          <Input id="abo-link" readOnly value={link} onFocus={(event) => event.currentTarget.select()} />
          <Button variant="outline" onClick={() => void copy()}>
            <Copy className="h-4 w-4" aria-hidden="true" />
            Kopieren
          </Button>
        </div>
        <p role="status" className="mt-1.5 text-[0.867rem] text-muted">
          {copied === "ja" && "Link kopiert."}
          {copied === "nein" && "Kopieren ging nicht. Link markieren und selbst kopieren."}
          {copied === null && "Wer den Link hat, sieht deine Termine und Aufgaben."}
        </p>
      </div>
      <dl className="space-y-2 text-[0.933rem]">
        <div>
          <dt className="font-medium">Apple Kalender</dt>
          <dd className="text-muted">„In Kalender öffnen“ antippen und das Abo bestätigen.</dd>
        </div>
        <div>
          <dt className="font-medium">Google Kalender</dt>
          <dd className="text-muted">
            Google erreicht PaperMind nicht, das Abo klappt dort nicht. Datei herunterladen und unter „Einstellungen,
            Importieren“ einlesen.
          </dd>
        </div>
      </dl>
      <div className="flex flex-wrap items-start gap-2">
        <Button asChild>
          <a href={link.replace(/^https?:/, "webcal:")}>
            <ExternalLink className="h-4 w-4" aria-hidden="true" />
            In Kalender öffnen
          </a>
        </Button>
        <RenewLink onRenewed={() => setCopied(null)} />
      </div>
    </div>
  );
}

function RenewLink({ onRenewed }: { onRenewed: () => void }) {
  const [asking, setAsking] = useState(false);
  const renew = useRenewFeed();
  if (!asking) {
    return (
      <Button variant="ghost" onClick={() => setAsking(true)}>
        <RefreshCw className="h-4 w-4" aria-hidden="true" />
        Neuen Link erstellen
      </Button>
    );
  }
  const onSuccess = () => {
    setAsking(false);
    onRenewed();
  };
  return (
    <div role="alert" className="w-full">
      <p className="font-medium">Der alte Link funktioniert danach nicht mehr.</p>
      <div className="mt-2 flex flex-wrap gap-2">
        <Button
          variant="outline"
          size="sm"
          disabled={renew.isPending}
          onClick={() => renew.mutate(undefined, { onSuccess })}
        >
          Neuen Link erstellen
        </Button>
        <Button variant="ghost" size="sm" onClick={() => setAsking(false)}>
          Abbrechen
        </Button>
      </div>
      {renew.isError && <ErrorState className="mt-2" title="Kein neuer Link" error={renew.error} />}
    </div>
  );
}
