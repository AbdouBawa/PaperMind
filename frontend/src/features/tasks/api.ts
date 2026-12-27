/** Aufrufe ans Backend. */

import { api, toQuery } from "@/lib/apiClient";
import type { Task, TaskChanges, TaskInput, TaskStatus } from "./types";

export interface TaskFilter {
  status?: TaskStatus;
  due_before?: string;
  doc_id?: number;
  upload_id?: number;
}

export const getTasks = (filter: TaskFilter = {}) => api<Task[]>(`/tasks${toQuery(filter)}`);

export const createTask = (input: TaskInput) => api<Task>("/tasks", { method: "POST", body: JSON.stringify(input) });

export const updateTask = (id: number, changes: TaskChanges) =>
  api<Task>(`/tasks/${id}`, { method: "PATCH", body: JSON.stringify(changes) });

export const deleteTask = (id: number) => api<void>(`/tasks/${id}`, { method: "DELETE" });
