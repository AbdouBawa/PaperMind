import type { DropdownOption } from "@/components/ui/Dropdown";
import type { TaskPriority } from "./types";

export const PRIORITY_OPTIONS: DropdownOption<TaskPriority>[] = [
  { value: "niedrig", label: "niedrig" },
  { value: "mittel", label: "mittel" },
  { value: "hoch", label: "hoch" },
];
