/** Datentypen der Backend-API für die Kennzahlen (siehe docs/api.md). */

export interface Stats {
  documents_total: number | null;
  uploads_last_7_days: number;
  tasks_open: number;
  tasks_overdue: number;
  tasks_due_this_week: number;
  tasks_done: number;
}
