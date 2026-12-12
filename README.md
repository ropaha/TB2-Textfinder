# TB2-Textfinder

<p align="center"><img src="images/logo.svg" alt="TB2-Textfinder Bandzugfeder-Logo" width="150"></p>

Ein kleines Windows-Programm zum Durchsuchen von `.TB2`-Dateien nach Texten, die in unterschiedlichen Signum-/SignumNext-Dateigenerationen gespeichert sein können.

**Aktueller Entwicklungsstand:** 2.3.2-dev (letztes Release: 2.3.1). · [Änderungsverlauf](CHANGELOG.md) · [English version](README_EN.md)

![TB2-Textfinder Projektbanner](images/banner.svg)

## Wie dieses Projekt entstanden ist

Der Anlass war ein ganz praktisches Problem aus dem Steinmetzhandwerk: Eine Steininschrift aus dem Jahr 1992 sollte ergänzt werden. Die damalige Beschriftung war noch als Signum-Datei vorhanden – nur welche der vielen Dateien aus diesem Jahr war die richtige?

Um die Vorlage wiederzufinden, musste ich zahlreiche Dateien einzeln in Signum öffnen und durchsehen. Das hat funktioniert, war aber mühsam und zeitaufwendig. Daraus entstand die Idee für den TB2-Textfinder: Warum nicht die alten Dateien direkt nach einem Namen oder einem Text durchsuchen und sich die passenden Dateipfade anzeigen lassen?

Das Programm ist deshalb in erster Linie ein Werkzeug für meinen eigenen Arbeitsalltag. Vielleicht kennt aber auch der eine oder andere Kollege die Situation: Alte digitale Vorlagen sind noch da, doch die Suche nach der richtigen Datei dauert länger als die eigentliche Arbeit.

Die bisher untersuchten Dateien lassen sich in meinem Bestand inzwischen praktisch vollständig bearbeiten beziehungsweise nach manueller Prüfung gezielt ausnehmen. Andere Bestände können bislang unbekannte Dateimuster enthalten; eine vollständige Erkennung aller Signum-Varianten ist nicht garantiert.

## Entwicklung und KI-Unterstützung

Dieses Projekt entstand in enger Zusammenarbeit zwischen Mensch und künstlicher Intelligenz.

- **Roga (ropaha)** – Projektinitiator, fachliche Anforderungen, Reverse Engineering, Praxistests, Qualitätssicherung und Release-Management.
- **ChatGPT (OpenAI), genannt Cortana** – Softwarearchitektur, Implementierung, Refactoring, Fehleranalyse, automatisierte Tests und Dokumentation.
- **Claude (Anthropic)** – ergänzende unabhängige Code-Reviews, Qualitätsanalyse und Verbesserungsvorschläge.

Die Nutzung künstlicher Intelligenz ist ein bewusster und transparenter Bestandteil dieses Projekts. Entscheidungen über Änderungen und Veröffentlichungen sowie die abschließende Prüfung liegen beim Projektverantwortlichen.

## Funktionen

- Durchsucht einen gewählten Ordner nach `.TB2`- und `.TBL`-Dateien, auf Wunsch einschließlich Unterordnern.
- Sucht Klartext und mehrere bislang empirisch beobachtete Glyphen-/Datensatzmuster; optional Ganzwortsuche mit optimierter Grenzprüfung.
- Erkannte JPEG-Bereiche werden übersprungen, damit Bildmetadaten keine Texttreffer erzeugen.
- Filtert erkennbare eingebettete Ressourcen- und Netzwerkdateipfade, um Fehlalarme zu reduzieren.
- Zeigt nach der Suche die benötigte Laufzeit an.
- **Info**-Fenster mit Hinweisen und vollständiger MIT-Lizenz.
- Ignoriert standardmäßig die Groß-/Kleinschreibung, auch bei deutschen Umlauten.
- Zeigt vollständige Dateipfade an.
- Trefferpfade können kopiert oder als TXT-Datei gespeichert werden.
- Treffer lassen sich per Doppelklick oder über **Datei öffnen** mit der in Windows verknüpften Anwendung öffnen.
- TB2-Dateien werden nur gelesen und nicht verändert.

## Weitere Werkzeuge

- **Textcounter:** Zeichen (ohne Leerzeichen) und Zeilen nach Schriftart zählen. Start über `TB2_Textcounter.py`, Build über `packaging/Build_EXE.bat`.

- **Signum Analyzer:** Dateiversionen, Zeichen und Zeilen analysieren, offene Prüffälle in Signum kontrollieren und bestätigte Fälle dauerhaft ignorieren. Start über `Start_TB2_Analyzer.bat`. [Anleitung](docs/signum-analyzer.md).

### Interne Entwicklungswerkzeuge

- **Negativtester:** Auffällige Dateien prüfen, filtern, ignorieren und als TXT/Diagnose-ZIP exportieren. Start über `tools/Start_Negativtester.bat`.
- **Regressionstester:** Referenz erstellen und spätere Erkennungsergebnisse einschließlich Zeichenfolgen vergleichen. Start über `tools/Start_Regressiontester.bat`; kompakte JSON-Berichte enthalten Abweichungen und Summen.

## Einstellungen und Ignorierliste

Unter `%LOCALAPPDATA%\Signum Textfinder` liegen die gemeinsamen Einstellungen (`TB2-Textfinder.json`) und die zentrale Ignorierliste (`TB2-Ignore.json`). Suchordner, Suchoptionen und Exportordner werden gespeichert. Die Ignorierliste enthält absolute Dateipfade und SHA-256-Prüfsummen. Geänderte Dateien werden bei Auffälligkeiten erneut angezeigt. Vorhandene `ignore.txt` werden einmalig übernommen, ohne sie zu verändern oder zu löschen. Die zentrale Liste ist benutzer- und rechnerbezogen.

## Ressourcenkatalog

In **Einstellungen → Verzeichnisse** den Signum-Stammordner auswählen. Dieser muss die Unterordner `TBL`, `FNT`, `STN`, `ORN` und `BAU` enthalten. Der Signum-TBL-Ordner darf auch ein Unterordner innerhalb von `TBL` sein.

Der gemeinsame lokale Katalog `resources.json` unter `%LOCALAPPDATA%\Signum Textfinder` erfasst FNT-, FN2-, FN3-, STN-, ORN- und BAU-Dateien mit relativen Pfaden, Dateigrößen, Änderungszeitpunkten und SHA-256-Prüfsummen.

- Beim Programmstart werden neue, geänderte und entfernte Ressourcen automatisch berücksichtigt. Unveränderte Dateien werden anhand von Pfad, Größe und Änderungszeitpunkt erkannt und nicht erneut gehasht.
- Ein fehlender oder inkompatibler Katalog wird bei gültigem Stammordner neu aufgebaut, auch wenn die automatische Prüfung deaktiviert ist.
- Unter **Einstellungen → Ressourcenkatalog** lässt sich die automatische Prüfung deaktivieren. Die drei Anwenderprogramme zeigen dann einen dauerhaften Hinweis an. Änderungen am Ressourcenbestand können bis zur nächsten Aktualisierung unberücksichtigt bleiben.
- **Ressourcenkatalog neu erstellen** berechnet alle Prüfsummen erneut, unabhängig von der automatischen Prüfung. Änderungen am Stammordner müssen vorher gespeichert werden.
- Bei längeren automatischen Prüfungen erscheint nach 1,5 Sekunden eine Fortschrittsanzeige. Bei Lesefehlern bleibt der bisherige Katalog erhalten.

Die Ressourcen selbst werden bei der Katalogerstellung nicht verändert. Die internen Entwicklungswerkzeuge behalten ihren eigenen Ressourcendialog für Diagnosezwecke.

## Textcounter: identische Schriften

Der Textcounter fasst eindeutig zugeordnete Signum-Schriften mit identischen SHA-256-Prüfsummen automatisch zusammen, auch wenn ihre Dateinamen oder Verzeichnisse abweichen. Voraussetzung ist ein gültiger Ressourcenkatalog für den eingestellten Signum-Stammordner.

- Der bevorzugte Gruppenname stammt aus der geringsten Verzeichnistiefe; bei gleicher Tiefe werden die Pfadbestandteile alphabetisch verglichen.
- Gruppen zeigen den Schriftnamen ohne Pfad, sofern dieser eindeutig ist. Bei Namenskonflikten bleiben die Pfade sichtbar.
- Aufklappen zeigt die tatsächlich gezählten Originalnamen und relativen Pfade mit ihren Zeichenanzahlen. **Alle aufklappen / Alle zuklappen** wechselt zwischen beiden Ansichten.
- Die Sortierung gilt auch innerhalb jeder Gruppe. Die Gesamtzeichenanzahl bleibt unverändert.
- Nicht eindeutig zuordenbare Schriften bleiben einzeln; ohne passenden Katalog erfolgt keine Zusammenfassung. Auch nach einem Abbruch bleiben die bisherigen Zählergebnisse sichtbar.

## Sprachen und Übersetzungen

Die Programmoberfläche steht in Deutsch, Englisch, Dänisch, Französisch, Italienisch, Niederländisch und Polnisch zur Verfügung. Die Sprache lässt sich im gemeinsamen Einstellungsdialog ohne Neustart wechseln.

**Hinweis:** Die Übersetzungen aus dem Deutschen wurden mithilfe künstlicher Intelligenz (KI) erstellt und können sprachliche oder fachliche Fehler enthalten. Korrekturvorschläge sind willkommen und können über [GitHub Issues](https://github.com/ropaha/TB2-Textfinder/issues) gemeldet werden.

## Programmoberfläche

![Schematische Vorschau der Programmoberfläche](images/screenshot.svg)

*Hinweis: Dies ist eine schematische Vorschau, kein echter Screenshot eines laufenden Programms. Das tatsächliche Erscheinungsbild kann je nach Version und Windows-Design abweichen.*

## Starten

Voraussetzung: Windows und Python 3.10 oder neuer mit Tkinter.

1. Dieses Repository herunterladen oder klonen.
2. `Start_TB2_Textfinder.bat` doppelt anklicken.
3. Suchbegriff und Ordner auswählen und auf **Suchen** klicken.

Für den direkten Start des Python-Skripts werden keine zusätzlichen Pakete benötigt. Die Hauptprogramme benötigen das Paket `tb2/` im Projektordner.

## Windows-EXE herunterladen oder selbst erstellen

### Fertige EXE aus einem GitHub-Release

1. Unter [Releases](https://github.com/ropaha/TB2-Textfinder/releases) die gewünschte Version öffnen.
2. Unter **Assets** `TB2_Textfinder.exe`, `TB2_Textcounter.exe` oder `TB2_Analyzer.exe` herunterladen.
3. Die heruntergeladene EXE unter Windows starten. Eine Python-Installation ist dafür nicht erforderlich.

**Hinweis zu Microsoft Defender SmartScreen:** Windows kann beim Start einer heruntergeladenen EXE die Meldung **„Der Computer wurde durch Windows geschützt“** mit **„Unbekannter Herausgeber“** anzeigen. Die Programme sind derzeit nicht digital signiert. Außerdem können Browser Downloads als Dateien aus dem Internet kennzeichnen (Mark of the Web), wodurch Windows eine Reputationsprüfung auslöst. Eine solche Warnung bedeutet nicht automatisch, dass die Datei schädlich ist. Prüfe die Downloadquelle und führe nur Dateien aus, denen du vertraust.

#### Integrität der EXE-Dateien überprüfen (SHA-256)

GitHub stellt unter **Assets** für jede veröffentlichte EXE-Datei eine SHA-256-Prüfsumme bereit. Damit kannst du überprüfen, ob die heruntergeladene Datei mit der veröffentlichten Datei übereinstimmt.

**PowerShell:**

```powershell
Get-FileHash "C:\Pfad\TB2_Textfinder.exe" -Algorithm SHA256
```

**Alternativ über die Windows-Eingabeaufforderung (CMD):**

```cmd
certutil -hashfile "C:\Pfad\TB2_Textfinder.exe" SHA256
```

Vergleiche den ausgegebenen 64-stelligen Hexadezimalwert mit der auf GitHub angegebenen SHA-256-Prüfsumme (ohne das Präfix `sha256:`). Groß- und Kleinschreibung spielen dabei keine Rolle.

**Automatischer Vergleich mit PowerShell:**

```powershell
(Get-FileHash "C:\Pfad\TB2_Textfinder.exe" -Algorithm SHA256).Hash -eq "ERWARTETER-HASH"
```

- `True`: Die Prüfsummen stimmen überein.
- `False`: Die Prüfsummen stimmen nicht überein. Führe die Datei nicht aus.

**Hinweis:** Eine übereinstimmende Prüfsumme bestätigt die Integrität gegenüber der veröffentlichten Datei, ersetzt jedoch keine digitale Signatur.

### EXE lokal aus dem Quellcode erstellen

1. Auf der [Repository-Startseite](https://github.com/ropaha/TB2-Textfinder) **Code → Download ZIP** wählen und das ZIP entpacken (alternativ das Repository klonen).
2. Python 3.10 oder neuer installieren.
3. Im Projektordner den Unterordner `packaging` öffnen und die Datei `Build_EXE.bat` per Doppelklick starten. Dadurch werden alle drei Anwenderprogramme erstellt.
4. Beim ersten Lauf wird eine Internetverbindung benötigt, um die Build-Abhängigkeiten zu installieren.
5. Die fertigen Dateien liegen unter `dist\\TB2_Textfinder.exe`, `dist\\TB2_Textcounter.exe` und `dist\\TB2_Analyzer.exe`.

Die Build-Skripte verwenden eine lokale virtuelle Umgebung unter `.venv`, installieren PyInstaller und erstellen eigenständige EXE-Dateien ohne zusätzliches Konsolenfenster.

**Warum lokal oft keine SmartScreen-Warnung erscheint:** Eine selbst erstellte EXE trägt normalerweise keine Internet-Downloadkennzeichnung. Das bedeutet jedoch **nicht**, dass sie automatisch sicherer ist. Je nach Windows-Konfiguration und Dateibehandlung kann auch bei lokal erstellten Dateien eine Sicherheitswarnung auftreten. Die Build-Skripte führen Python-Code aus und installieren Abhängigkeiten; verwende daher nur eine vertrauenswürdige Quelle.

Der manuelle GitHub-Actions-Test-Build stellt alle drei EXE-Dateien als gemeinsames Artefakt bereit. Der offizielle Release-Workflow veröffentlicht alle drei als einzelne Release-Assets. Negativtester und Regressionstester werden ab 2.0.0 nur als Python-Entwicklungswerkzeuge bereitgestellt. Frühere Releases bleiben unverändert. Alte EXEs in `dist` werden nicht automatisch gelöscht.

## Bisher untersuchte TB2-Muster

Die folgenden Muster wurden anhand der bislang vorliegenden Beispieldateien empirisch beobachtet:

- Datensatzabstand `0x6A` (106 Bytes) mit Marker `81 00 00`.
- Ein weiteres beobachtetes Markermuster mit 106-Byte-Abstand.
- Älteres Muster mit Abstand `0x50` (80 Bytes) und Marker `81 00 00`.
- Frühes Muster mit Abstand `0x50` (80 Bytes) und Marker `81 7C E9 E4 58 09`.
- Ein-Byte-Zeichenkodierungen wie CP850, CP437, CP1252 und Latin-1 werden bei den Glyphenprofilen berücksichtigt.

Dies ist **keine vollständige oder offizielle Spezifikation** des TB2-Dateiformats. Die Beobachtungen beruhen auf einer begrenzten Zahl von Beispieldateien. Ein Nichttreffer beweist daher nicht, dass der gesuchte Text in einer Datei fehlt.

## Tests

Die Parser-Tests verwenden künstlich erzeugte Bytefolgen und benötigen keine Kundendateien:

```powershell
py -3 -m pip install -r requirements-dev.txt
py -3 -m pytest -q
```

## Fehler melden

Programm- und Erkennungsfehler können über die [GitHub-Issue-Vorlage](https://github.com/ropaha/TB2-Textfinder/issues/new?template=bug_report.yml) gemeldet werden. Ohne GitHub-Konto ist eine Meldung per E-Mail an [textfinder@hagen.me](mailto:textfinder@hagen.me) möglich.

Bitte Programmname, Version (Infofenster), Fehlerbeschreibung, erwartetes und tatsächliches Ergebnis sowie möglichst die Windows- und Signum-Version angeben.

Bei Erkennungsfehlern werden zusätzlich benötigt:

- Die betroffene TB2-/TBL-Datei.
- Die zugehörige LST-Datei: Vorlage in Signum öffnen und die Textliste aus dem Textdialog als LST-Datei exportieren.
- Bei Bedarf die betroffenen Schriftdateien (nach Rückfrage).

**Datenschutz:** Diese Dateien nicht öffentlich an ein GitHub-Issue anhängen. Bitte ausschließlich privat per E-Mail senden, gegebenenfalls mit Issue-Nummer. Vor dem Versand prüfen, ob die Weitergabe zulässig ist.

## Datenschutz

Die Suche läuft lokal auf dem Rechner. Das Programm lädt keine TB2-Dateien hoch und verändert sie nicht. Vor dem Teilen von Beispieldateien bitte prüfen, ob diese Kunden- oder andere vertrauliche Daten enthalten.

## Lizenz

Dieses Projekt steht unter der **MIT-Lizenz**. Den vollständigen Lizenztext findest du in [LICENSE](LICENSE) und über **Info → MIT-Lizenz anzeigen** im Programm.

## Hinweis

Dieses Projekt ist ein unabhängiges Community-Projekt zur Untersuchung von TB2-Dateien. Es ist nicht mit dem Hersteller von Signum/SignumNext verbunden, wird von diesem nicht unterstützt und ist kein offizielles Produkt.

## Zentrales Buildsystem

`packaging/build.py` enthält die gemeinsame PyInstaller-Konfiguration für lokale Builds und beide GitHub-Workflows. `packaging/Build_EXE.bat` bleibt als einziger Build-Starter erhalten. Alternativ: `python packaging/build.py all --local`; einzelne Ziele: `textfinder`, `textcounter`, `analyzer`. Mit `--dry-run` werden die Befehle ohne Build angezeigt.
