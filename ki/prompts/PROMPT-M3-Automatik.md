# Prompt: Meilenstein 3 in VS Code selbstständig fertigbauen

1. Projektordner in VS Code öffnen, neuen Claude-Code-Tab öffnen, unten im Eingabefeld den Modus **Auto** wählen.
2. Den Block unten einfügen und abschicken. Die ersten Minuten dabeibleiben: Änderungen an Regeldateien fragen nach.
3. VS Code offen lassen, der Mac darf nicht schlafen. Nach einem Abbruch denselben Block noch einmal schicken, es geht beim
   letzten Stand weiter. Nur eine Sitzung gleichzeitig an diesem Ordner arbeiten lassen.

```text
/goal Lies .claude/skills/m3-weiterbauen/SKILL.md vollständig und arbeite genau danach. Das Ziel ist erreicht, wenn alles im Verlauf gezeigt ist: (1) Die Stand-Tabelle in ki/uebergabe/UEBERGABE-M3-Automatik.md wurde ausgegeben, und jede Zeile 0 bis 10 steht auf „fertig“ mit Commit oder auf „zurückgestellt“ mit konkretem Grund nach mindestens drei Ansätzen. (2) npm run check wurde danach ausgeführt und meldet, dass alle Prüfungen bestanden sind. (3) git status ist sauber, und nichts wurde gepusht. (4) Der Schlussbericht aus Abschnitt 7 steht da. Halte die harten Grenzen aus Abschnitt 5 immer ein, auch wenn das Ziel dadurch nur teilweise erreichbar ist. Höre spätestens nach 150 Runden auf und berichte den Stand.
```

Gibt es `/goal` nicht, stattdessen `/m3-weiterbauen` schicken und bei jedem Halt „weiter“ schreiben.
