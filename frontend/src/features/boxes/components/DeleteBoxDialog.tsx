import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogFooter } from "@/components/ui/dialog";
import { ErrorState } from "@/components/ui/states";
import { useDeleteBox } from "@/features/boxes/queries";
import type { Box } from "@/features/boxes/types";

/** Rückfrage vor dem Löschen einer Kiste. Die Dokumente selbst bleiben. */
export function DeleteBoxDialog({ box, onClose }: { box: Box; onClose: () => void }) {
  const remove = useDeleteBox();
  const count = box.documents === 1 ? "1 Dokument liegt" : `${box.documents} Dokumente liegen`;
  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent
        title={`Kiste ${box.number} löschen?`}
        description={
          box.documents > 0
            ? `${count} in dieser Kiste. Die Dokumente bleiben erhalten, PaperMind weiß danach aber nicht mehr, wo ihr Papier liegt.`
            : "In dieser Kiste liegt kein Dokument."
        }
      >
        {remove.isError && <ErrorState className="mt-4" title="Nicht gelöscht" error={remove.error} />}
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            Abbrechen
          </Button>
          <Button
            disabled={remove.isPending}
            onClick={() => remove.mutate({ number: box.number, withPlaces: box.documents > 0 }, { onSuccess: onClose })}
          >
            Löschen
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
