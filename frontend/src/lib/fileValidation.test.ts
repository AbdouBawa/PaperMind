import { describe, expect, it } from "vitest";
import { DEFAULT_ALLOWED_EXTENSIONS, checkFiles, fileKey } from "./fileValidation";

const LIMITS = { allowedExtensions: DEFAULT_ALLOWED_EXTENSIONS, maxUploadMb: 1 };

function makeFile(name: string, size = 100, lastModified = 1): File {
  return new File([new Uint8Array(size)], name, { lastModified });
}

describe("Prüfung ausgewählter Dateien", () => {
  it("nimmt erlaubte Formate unabhängig von der Schreibweise der Endung an", () => {
    const files = [makeFile("a.pdf"), makeFile("b.PNG"), makeFile("c.jpeg"), makeFile("d.TIF")];

    const result = checkFiles(files, new Set(), LIMITS);

    expect(result.accepted).toHaveLength(4);
    expect(result.rejected).toEqual([]);
  });

  it("lehnt falsche Formate mit klarer Meldung ab", () => {
    const result = checkFiles([makeFile("brief.docx"), makeFile("ohne_endung")], new Set(), LIMITS);

    expect(result.accepted).toEqual([]);
    expect(result.rejected[0]).toEqual({
      name: "brief.docx",
      reason: "Format nicht unterstützt (.docx). Erlaubt: PDF, PNG, JPG, JPEG, TIF, TIFF.",
    });
    expect(result.rejected[1].reason).toContain("ohne Endung");
  });

  it("lehnt zu große und leere Dateien ab", () => {
    const result = checkFiles([makeFile("riesig.pdf", 1024 * 1024 + 1), makeFile("leer.pdf", 0)], new Set(), LIMITS);

    expect(result.accepted).toEqual([]);
    expect(result.rejected[0].reason).toContain("Zu groß");
    expect(result.rejected[0].reason).toContain("höchstens 1 MB");
    expect(result.rejected[1].reason).toBe("Die Datei ist leer.");
  });

  it("erkennt doppelt ausgewählte Dateien, auch innerhalb derselben Auswahl", () => {
    const existing = makeFile("schon_da.pdf");
    const twice = makeFile("zweimal.pdf");

    const result = checkFiles([makeFile("schon_da.pdf"), twice, twice], new Set([fileKey(existing)]), LIMITS);

    expect(result.accepted).toEqual([twice]);
    expect(result.rejected.map((entry) => entry.reason)).toEqual([
      "Diese Datei ist schon ausgewählt.",
      "Diese Datei ist schon ausgewählt.",
    ]);
  });

  it("hält gleichnamige Dateien mit anderem Inhalt auseinander", () => {
    const result = checkFiles([makeFile("scan.pdf", 100), makeFile("scan.pdf", 200)], new Set(), LIMITS);

    expect(result.accepted).toHaveLength(2);
  });
});
