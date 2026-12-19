# Signum Textfinder

Die Suche liest die gespeicherten Schriftzeilen direkt aus der Dateistruktur. Ressourcenpfade und eingebettete Bilder werden nicht als Schrifttext durchsucht. Unvollständig lesbare Dokumente werden gesondert gemeldet.

Lokales Anwenderprogramm zur Textsuche in TB2-/TBL-Dateien. Start über `Start_Signum-Textfinder.bat` oder `Signum-Textfinder.exe`.

![Programmoberfläche](../images/screenshots/signum-textfinder-de.png)

## Bedienung

1. Suchordner innerhalb des Signum-TBL-Ordners auswählen.
2. Suchbegriff eingeben und bei Bedarf Unterordner einbeziehen.
3. Suchoptionen einstellen und **Suchen** starten.
4. Treffer auswählen, öffnen oder die Trefferpfade kopieren beziehungsweise als TXT speichern.

Die Suche verwendet die ursprünglichen gespeicherten Zeichen, auch wenn eine Schrift diese nicht darstellen kann. Textcounter und Analyzer können solche Zeichen bei bestimmten historischen Dateiversionen von der Zählung ausschließen. Siehe [Dateiformate und Dateiversionen](signum-formats-de.md).

## Suchoptionen

Standardmäßig wird ohne Beachtung der Groß-/Kleinschreibung gesucht, auch bei deutschen Umlauten. Die Ganzwortsuche berücksichtigt Wortgrenzen.

## Dateivorschau

Über **Vorschau** lassen sich Dateien ohne Start von Signum ansehen. Das separate Fenster folgt der Auswahl in der Trefferliste.

### Schrifttexte

Der Reiter **Schrifttexte** zeigt die erkannten Textzeilen und ihre Schriften.

![Dateivorschau – Schrifttexte](../images/screenshots/signum-textfinder-preview-text-de.png)

### Entwurf

Der Reiter **Entwurf** zeigt eine vorhandene gleichnamige JPG-Datei; fehlende oder möglicherweise veraltete Entwürfe werden gekennzeichnet.

![Dateivorschau – Entwurf](../images/screenshots/signum-textfinder-preview-image-de.png)

**Datei öffnen** verwendet die Windows-Dateizuordnung.

## Einstellungen

Der gemeinsame Signum-Stammordner und die Ordnerhistorie werden programmübergreifend verwendet. Siehe [Ersteinrichtung und Verzeichnisse](../README.md#ersteinrichtung-und-verzeichnisse).

## Grenzen und Datenschutz

Die Suche erfolgt lokal und verändert keine Originaldateien. Die Erkennung basiert auf empirisch untersuchten Dateiformaten. Ein Nichttreffer beweist nicht, dass der gesuchte Text fehlt; auch die Vorschau kann unvollständig sein.

Bei Problemen siehe [Fehler melden](../README.md#fehler-melden).

Weitere Informationen zum gemeinsamen Dialog: [Einstellungen](signum-settings-de.md).

Weitere Informationen: [Dateiformate und Dateiversionen](signum-formats-de.md).
