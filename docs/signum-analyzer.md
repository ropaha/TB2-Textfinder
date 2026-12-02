# Signum Analyzer

## Ziel
Portable, lokale Diagnose fremder Signum-Archive zur Verbesserung der gemeinsamen Parser.
Keine Netzwerkübertragung, keine Änderungen an Quelldateien.

## Phase 1
Aggregierte Dateiformat-, Zeilen-, Zeichen- und Warnungsstatistik, Parser-Prüfsummen,
Abbruchstatus und Fehlerkategorien. ZIP mit versioniertem summary.json.
Keine Dateinamen, Pfade, Texte, Schriftnamen, Rohdaten oder Fehlermeldungen im Export.
Keine Aussage über Vollständigkeit der Texterkennung: Dateien ohne erkannte Zeilen
können legitime Ressourcendokumente sein.

## Folgephasen
- Strukturdiagnostik und sichere, kategorisierte Parser-Telemetrie.
- Lokaler Ressourcenkatalog, Export ausschließlich freigegebener technischer Daten.
- Lokale Zuordnung von Diagnose-IDs zu Dateien für gezielte Gegenproben.
- GUI mit Vorschau, Abbruch und explizitem Export; keine automatische Übertragung.
- Originaldateien oder Binärausschnitte ausschließlich nach separater Freigabe.
- Vergleich unabhängiger Diagnosepakete und Test gegen SignumNext.
- Portable EXE nach erfolgreichem Datenschutz- und Funktionstest.

## Datenschutz
Unbekannte Binärdaten können personenbezogene Informationen enthalten. Deshalb
kein automatischer Rohdatenexport. Aggregierte Statistiken sind datensparsam,
aber nicht als garantiert anonym zu bezeichnen. Vor Weitergabe prüfen.
