import { describe, expect, it } from "vitest";
import { URGENCY_TEXT_CLASS, daysUntil, dueLabel, dueUrgency } from "./due";

// Fester „heutiger“ Tag, damit die Tests nicht vom Kalender abhängen
const TODAY = new Date(2026, 10, 16, 15, 30); // 16.11.2026, nachmittags

describe("Dringlichkeit nach Fälligkeit", () => {
  it("zählt ganze Tage unabhängig von der Uhrzeit", () => {
    expect(daysUntil("2026-11-16", TODAY)).toBe(0);
    expect(daysUntil("2026-11-17", TODAY)).toBe(1);
    expect(daysUntil("2026-11-10", TODAY)).toBe(-6);
  });

  it("stuft vergangene Fristen als überfällig ein", () => {
    expect(dueUrgency("2026-11-15", "offen", TODAY)).toBe("ueberfaellig");
  });

  it("zählt heute und die sechs folgenden Tage zu dieser Woche", () => {
    expect(dueUrgency("2026-11-16", "offen", TODAY)).toBe("diese_woche");
    expect(dueUrgency("2026-11-22", "offen", TODAY)).toBe("diese_woche");
  });

  it("stuft alles ab dem siebten Tag als später ein", () => {
    expect(dueUrgency("2026-11-23", "offen", TODAY)).toBe("spaeter");
  });

  it("behandelt Aufgaben ohne Frist und erledigte Aufgaben neutral", () => {
    expect(dueUrgency(null, "offen", TODAY)).toBe("ohne_frist");
    expect(dueUrgency("2026-01-01", "erledigt", TODAY)).toBe("erledigt");
  });

  it("ordnet überfällig rot, diese Woche gelb und später neutral zu", () => {
    expect(URGENCY_TEXT_CLASS.ueberfaellig).toBe("text-danger");
    expect(URGENCY_TEXT_CLASS.diese_woche).toBe("text-warn");
    expect(URGENCY_TEXT_CLASS.spaeter).toBe("text-muted");
  });

  it("beschreibt die Frist in Worten", () => {
    expect(dueLabel("2026-11-16", TODAY)).toBe("heute");
    expect(dueLabel("2026-11-17", TODAY)).toBe("morgen");
    expect(dueLabel("2026-11-20", TODAY)).toBe("in 4 Tagen");
    expect(dueLabel("2026-11-15", TODAY)).toBe("seit gestern überfällig");
    expect(dueLabel("2026-11-11", TODAY)).toBe("seit 5 Tagen überfällig");
    expect(dueLabel("2026-12-24", TODAY)).toBe("24.12.2026");
    expect(dueLabel(null, TODAY)).toBe("ohne Frist");
  });
});
