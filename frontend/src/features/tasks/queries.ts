/** Serverdaten über TanStack Query: Schlüssel, Abrufe und Änderungen. */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { statsKey } from "@/lib/queryKeys";
import { type TaskFilter, createTask, deleteTask, getTasks, updateTask } from "./api";
import type { TaskChanges, TaskInput } from "./types";

const queryKeys = {
  tasks: (filter: TaskFilter) => ["tasks", filter] as const,
};

export const useTasks = (filter: TaskFilter = {}) =>
  useQuery({ queryKey: queryKeys.tasks(filter), queryFn: () => getTasks(filter) });

/** Nach jeder Änderung an Aufgaben sind Listen und Kennzahlen veraltet. */
function useInvalidateTasks() {
  const client = useQueryClient();
  return () => {
    void client.invalidateQueries({ queryKey: ["tasks"] });
    void client.invalidateQueries({ queryKey: statsKey });
    // Unsichere Fristen stehen auch unter „Prüfen“
    void client.invalidateQueries({ queryKey: ["review"] });
  };
}

export function useCreateTask() {
  const invalidate = useInvalidateTasks();
  return useMutation({ mutationFn: (input: TaskInput) => createTask(input), onSuccess: invalidate });
}

export function useUpdateTask() {
  const invalidate = useInvalidateTasks();
  return useMutation({
    mutationFn: ({ id, changes }: { id: number; changes: TaskChanges }) => updateTask(id, changes),
    onSuccess: invalidate,
  });
}

export function useDeleteTask() {
  const invalidate = useInvalidateTasks();
  return useMutation({ mutationFn: (id: number) => deleteTask(id), onSuccess: invalidate });
}
