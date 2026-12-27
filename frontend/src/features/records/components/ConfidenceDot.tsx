import { AMPEL_LABEL, type Ampel } from "@/features/records/fields";
import { cn } from "@/lib/cn";

const DOT_CLASS: Record<Ampel, string> = {
  gruen: "bg-ok",
  gelb: "bg-warn",
  rot: "bg-danger",
};

/** Ampelpunkt mit Textalternative, damit die Bedeutung nicht nur an der Farbe hängt. */
export function ConfidenceDot({ ampel, className }: { ampel: Ampel; className?: string }) {
  return (
    <span
      role="img"
      aria-label={`Ampel: ${AMPEL_LABEL[ampel]}`}
      data-ampel={ampel}
      className={cn("inline-block h-2.5 w-2.5 shrink-0 rounded-full", DOT_CLASS[ampel], className)}
    />
  );
}
