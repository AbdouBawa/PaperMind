/** Die Felder zum Filtern und Ordnen, auf breiten Bildschirmen in der Seite, am Handy im Dialog. */

import { DatePicker } from "@/components/ui/DatePicker";
import { Dropdown, type DropdownOption } from "@/components/ui/Dropdown";
import { Label } from "@/components/ui/label";
import { GROUP_OPTIONS, type ListState, SORT_OPTIONS } from "@/features/documents/listState";

interface FieldsProps {
  list: ListState;
  /** Die Felder können zweimal auf der Seite stehen, ihre IDs müssen sich unterscheiden */
  idPrefix: string;
}

const SELECTS = [
  { key: "person", label: "Person" },
  { key: "absender", label: "Absender" },
  { key: "typ", label: "Typ" },
] as const;

interface FilterFieldsProps extends FieldsProps {
  options: Record<(typeof SELECTS)[number]["key"], DropdownOption[]>;
}

export function FilterFields({ list, options, idPrefix }: FilterFieldsProps) {
  const { von, bis } = list.filters;
  return (
    <>
      {SELECTS.map(({ key, label }) => (
        <div key={key} className="col-span-2 min-w-0 md:col-span-1">
          <Label htmlFor={idPrefix + key}>{label}</Label>
          <Dropdown
            id={idPrefix + key}
            label={label}
            value={list.filters[key]}
            options={options[key]}
            onChange={(value) => list.setParam(key, value)}
          />
        </div>
      ))}
      <div className="min-w-0">
        <Label htmlFor={`${idPrefix}von`}>Datum von</Label>
        <DatePicker
          id={`${idPrefix}von`}
          label="Datum von"
          value={von}
          max={bis || undefined}
          onChange={(value) => list.setParam("von", value)}
        />
      </div>
      <div className="min-w-0">
        <Label htmlFor={`${idPrefix}bis`}>Datum bis</Label>
        <DatePicker
          id={`${idPrefix}bis`}
          label="Datum bis"
          alignEnd
          value={bis}
          min={von || undefined}
          onChange={(value) => list.setParam("bis", value)}
        />
      </div>
    </>
  );
}

export function OrderFields({ list, idPrefix }: FieldsProps) {
  return (
    <>
      <div className="col-span-2 min-w-0 md:col-span-1">
        <Label htmlFor={`${idPrefix}sortierung`}>Sortierung</Label>
        <Dropdown
          id={`${idPrefix}sortierung`}
          label="Sortierung"
          value={list.query.sort ?? "-created"}
          options={SORT_OPTIONS}
          onChange={(value) => list.setParam("sort", value)}
        />
      </div>
      <div className="col-span-2 min-w-0 md:col-span-1">
        <Label htmlFor={`${idPrefix}gruppierung`}>Gruppierung</Label>
        <Dropdown
          id={`${idPrefix}gruppierung`}
          label="Gruppierung"
          value={list.grouping}
          options={GROUP_OPTIONS}
          onChange={list.changeGrouping}
        />
      </div>
    </>
  );
}
