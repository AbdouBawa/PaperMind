import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogFooter } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ErrorState } from "@/components/ui/states";

interface PersonNameDialogProps {
  title: string;
  description?: string;
  initialName: string;
  submitLabel: string;
  saving: boolean;
  error: unknown;
  onSubmit: (name: string) => void;
  onClose: () => void;
}

/** Fragt nach einem Namen, zum Anlegen und zum Umbenennen. */
export function PersonNameDialog(props: PersonNameDialogProps) {
  const [name, setName] = useState(props.initialName);
  return (
    <Dialog open onOpenChange={(open) => !open && props.onClose()}>
      <DialogContent title={props.title} description={props.description}>
        <form
          onSubmit={(event) => {
            event.preventDefault();
            if (name.trim()) props.onSubmit(name.trim());
          }}
        >
          <Label htmlFor="person-name">Vor- und Nachname</Label>
          <Input
            id="person-name"
            className="mt-1.5"
            autoFocus
            maxLength={100}
            value={name}
            onChange={(event) => setName(event.target.value)}
          />
          {props.error ? (
            <ErrorState className="mt-4" title="Der Name wurde nicht gespeichert" error={props.error} />
          ) : null}
          <DialogFooter>
            <Button variant="outline" onClick={props.onClose}>
              Abbrechen
            </Button>
            <Button type="submit" disabled={!name.trim() || props.saving}>
              {props.submitLabel}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
