/** Serverdaten über TanStack Query: Schlüssel, Abrufe und Änderungen. */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef } from "react";
import { acceptProposals, confirmRecord, decideField, getRecord, undoChange } from "./api";
import type { DocumentRecord } from "./types";

const recordKey = (uploadId: number) => ["records", uploadId] as const;

// Solange etwas auf Paperless wartet, fragt die Seite nach
const WAITING_INTERVAL = 2_000;
const MISSING_INTERVAL = 5_000;
const MISSING_TRIES = 36;

export function useRecord(uploadId: number) {
  const client = useQueryClient();
  const record = useQuery({
    queryKey: recordKey(uploadId),
    queryFn: () => getRecord(uploadId),
    retry: false,
    refetchInterval: ({ state }) => {
      // Noch nicht ausgewertet: eine Weile nachfragen, danach reicht das nächste Öffnen der Seite
      if (state.status === "error") return state.errorUpdateCount < MISSING_TRIES ? MISSING_INTERVAL : false;
      return (state.data?.sync.waiting ?? 0) > 0 ? WAITING_INTERVAL : false;
    },
  });
  // Ist alles eingetragen, zeigen Titel und Liste aus Paperless noch den alten Stand
  const waiting = record.data?.sync.waiting ?? 0;
  const before = useRef(waiting);
  useEffect(() => {
    if (before.current > 0 && waiting === 0) void client.invalidateQueries({ queryKey: ["documents"] });
    before.current = waiting;
  }, [client, waiting]);
  return record;
}

/** Jede Antwort enthält den neuen Stand. Prüfliste, Person und Dokumentliste hängen davon ab. */
function useRecordSaved() {
  const client = useQueryClient();
  return (record: DocumentRecord) => {
    client.setQueryData(recordKey(record.upload_id), record);
    return Promise.all(
      [["review"], ["persons"], ["documents"]].map((queryKey) => client.invalidateQueries({ queryKey })),
    );
  };
}

export function useDecideField(uploadId: number) {
  return useMutation({
    mutationFn: ({ key, value }: { key: string; value: string | null }) => decideField(uploadId, key, value),
    onSuccess: useRecordSaved(),
  });
}

export function useAcceptProposals(uploadId: number) {
  return useMutation({
    mutationFn: (values: Record<string, string>) => acceptProposals(uploadId, values),
    onSuccess: useRecordSaved(),
  });
}

export function useConfirmRecord(uploadId: number) {
  return useMutation({ mutationFn: () => confirmRecord(uploadId), onSuccess: useRecordSaved() });
}

export function useUndoChange() {
  return useMutation({ mutationFn: undoChange, onSuccess: useRecordSaved() });
}
