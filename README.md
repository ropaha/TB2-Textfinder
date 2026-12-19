# TB2-Textfinder

<p align="center"><img src="images/logo.svg" alt="TB2-Textfinder Bandzugfeder-Logo" width="150"></p>

Ein kleines Windows-Programm zum Durchsuchen von `.TB2`-Dateien nach Texten, die in unterschiedlichen Signum-/SignumNext-Dateigenerationen gespeichert sein können.

**Aktueller Entwicklungsstand:** 2.5.1-dev (letztes Release: 2.5.0). · [Änderungsverlauf](CHANGELOG.md) · [English version](README_EN.md)

![TB2-Textfinder Projektbanner](images/banner.svg)

## Wie dieses Projekt entstanden ist

Der Anlass war ein ganz praktisches Problem aus dem Steinmetzhandwerk: Eine Steininschrift aus dem Jahr 1992 sollte ergänzt werden. Die damalige Beschriftung war noch als Signum-Datei vorhanden – nur welche der vielen Dateien aus diesem Jahr war die richtige?

Um die Vorlage wiederzufinden, musste ich zahlreiche Dateien einzeln in Signum öffnen und durchsehen. Das hat funktioniert, war aber mühsam und zeitaufwendig. Daraus entstand die Idee für den TB2-Textfinder: Warum nicht die alten Dateien direkt nach einem Namen oder einem Text durchsuchen und sich die passenden Dateipfade anzeigen lassen?

Das Programm ist deshalb in erster Linie ein Werkzeug für meinen eigenen Arbeitsalltag. Vielleicht kennt aber auch der eine oder andere Kollege die Situation: Alte digitale Vorlagen sind noch da, doch die Suche nach der richtigen Datei dauert länger als die eigentliche Arbeit.

Die bisher untersuchten Dateien lassen sich in meinem Bestand inzwischen praktisch vollständig bearbeiten beziehungsweise nach manueller Prüfung gezielt ausnehmen. Andere Bestände können bislang unbekannte Dateiformate oder Strukturen enthalten; eine vollständige Erkennung aller Signum-Varianten ist nicht garantiert.

## Entwicklung und KI-Unterstützung

Dieses Projekt entstand in enger Zusammenarbeit zwischen Mensch und künstlicher Intelligenz.

- **Roga (ropaha)** – Projektinitiator, fachliche Anforderungen, Reverse Engineering, Praxistests, Qualitätssicherung und Release-Management.
- **ChatGPT (OpenAI), genannt Cortana** – Softwarearchitektur, Implementierung, Refactoring, Fehleranalyse, automatisierte Tests und Dokumentation.
- **Claude (Anthropic)** – ergänzende unabhängige Code-Reviews, Qualitätsanalyse und Verbesserungsvorschläge.

Die Nutzung künstlicher Intelligenz ist ein bewusster und transparenter Bestandteil dieses Projekts. Entscheidungen über Änderungen und Veröffentlichungen sowie die abschließende Prüfung liegen beim Projektverantwortlichen.

## Programmdokumentation

Die Offline-Hilfe ist über **Hilfe** oder F1 erreichbar. Beim Start aus dem Python-Quellcode wird für die Hilfe zusätzlich `python -m pip install Markdown` benötigt.

[Textfinder](docs/signum-textfinder-de.md) · [Textcounter](docs/signum-textcounter-de.md) · [Analyzer](docs/signum-analyzer-de.md) · [Einstellungen](docs/signum-settings-de.md) · [Dateiformate und Dateiversionen](docs/signum-formats-de.md)

## Funktionen

- Durchsucht einen gewählten Ordner nach `.TB2`- und `.TBL`-Dateien, auf Wunsch einschließlich Unterordnern.
- Durchsucht gespeicherte Schriftzeilen mit einem versionsabhängigen strukturbasierten Parser; optional Ganzwortsuche.
- Bilddaten und Ressourcenpfade werden nicht als Schrifttext durchsucht.
- Meldet unbekannte Dateiversionen und Dateiköpfe mit exportierbarer Pfadliste.
- Zeigt nach der Suche die benötigte Laufzeit an.
- **Info**-Fenster mit Hinweisen und vollständiger MIT-Lizenz.
- Ignoriert standardmäßig die Groß-/Kleinschreibung, auch bei deutschen Umlauten.
- Zeigt vollständige Dateipfade an.
- Trefferpfade können kopiert oder als TXT-Datei gespeichert werden.
- Treffer lassen sich per Doppelklick oder über **Datei öffnen** mit der in Windows verknüpften Anwendung öffnen.
- TB2-Dateien werden nur gelesen und nicht verändert.

## Textfinder und Negativtester: Dateivorschau

Nach einer Suche oder Prüfung einen Eintrag markieren und auf **Vorschau** klicken. Ein separates, nicht modales Fenster zeigt den Dateipfad und die erkannten Textzeilen mit ihrer jeweiligen Schrift in einer Tabelle an, ohne Signum zu starten.

- Die Vorschau folgt automatisch der Auswahl in der Trefferliste. Haupt- und Vorschaufenster lassen sich nebeneinander oder untereinander anordnen; mit den Pfeiltasten können die Treffer durchgegangen werden.
- Die Spaltenbreiten passen sich dem Inhalt an und lassen sich manuell ändern. Lange Zeilen können horizontal gescrollt werden.
- **Datei öffnen** öffnet den angezeigten Entwurf über die Windows-Dateizuordnung.
- Der Reiter **Entwurf** zeigt eine gleichnamige JPG-Datei im selben Ordner proportional und an die Fenstergröße angepasst. Bei weniger als drei Zeichen pro Textzeile wird ein vorhandener Entwurf bevorzugt; kurze Textfragmente bleiben sichtbar. Fehlende, nicht lesbare oder möglicherweise veraltete JPG-Dateien werden durch einen Hinweis gekennzeichnet.
- Die Vorschau liest die Datei im Hintergrund mit dem gemeinsamen strukturbasierten Parser. Sie verändert keine Dateien. Unbekannte Formate und Sonderzeichen können zu unvollständiger oder abweichender Darstellung führen.

## Weitere Werkzeuge

- **Textcounter:** Zeichen (ohne Leerzeichen) und Zeilen nach Schriftart zählen. Start über `Signum_Textcounter.py`, Build über `packaging/Build_EXE.bat`.

- **Signum Analyzer:** Dateiversionen, Zeichen und Zeilen analysieren, offene Prüffälle in Signum kontrollieren und bestätigte Fälle dauerhaft ignorieren. Start über `Start_Signum-Analyzer.bat`. [Anleitung](docs/signum-analyzer-de.md).

### Interne Entwicklungswerkzeuge

- **Negativtester:** Auffällige Dateien prüfen, filtern, ignorieren und als TXT/Diagnose-ZIP exportieren. Start über `tools/Start_Signum-Negativtester.bat`.
- **Regressionstester:** Referenz erstellen und spätere Erkennungsergebnisse einschließlich Zeichenfolgen vergleichen. Start über `tools/Start_Signum-Regressiontester.bat`; kompakte JSON-Berichte enthalten Abweichungen und Summen.

## Einstellungen und Ignorierliste


Unter **Einstellungen → Allgemein** lässt sich **Letzte Fenstergröße merken** deaktivieren (standardmäßig aktiv). Die Fenstergrößen werden individuell gespeichert; Fensterpositionen werden nicht gespeichert. Bei deaktivierter Option öffnen sich die Fenster mit ihrer Mindestgröße. Vorhandene Größen bleiben erhalten und werden nach erneuter Aktivierung beim nächsten Öffnen wieder verwendet.

Unter `%LOCALAPPDATA%\Signum Textfinder` liegen die gemeinsamen Einstellungen (`settings.json`) und die zentrale Ignorierliste (`TB2-Ignore.json`). Eine vorhandene `TB2-Textfinder.json` wird automatisch übernommen, sofern noch keine `settings.json` existiert. Die alte Datei bleibt unverändert. Suchordner, Suchoptionen und Exportordner werden gespeichert. Die Ignorierliste enthält absolute Dateipfade und SHA-256-Prüfsummen. Geänderte Dateien werden bei Auffälligkeiten erneut angezeigt. Vorhandene `ignore.txt` werden einmalig übernommen, ohne sie zu verändern oder zu löschen. Die zentrale Liste ist benutzer- und rechnerbezogen.

## Ersteinrichtung und Verzeichnisse

Beim ersten Start ohne gültigen Signum-Stammordner führt ein Willkommensdialog zur Ordnerauswahl. Der Stammordner muss die Unterordner `TBL`, `FNT`, `STN`, `ORN` und `BAU` enthalten. Bei Abbruch wird das Programm nicht gestartet. Vorhandene gültige Einstellungen werden übernommen.

- Der gemeinsame Stammordner lässt sich unter **Einstellungen → Verzeichnisse** ändern. Der TBL-Ordner wird daraus automatisch abgeleitet.
- Die Ordnerauswahl im Hauptfenster aller fünf Programme bietet den TBL-Ordner und bis zu zehn zuletzt verwendete Unterordner. Die Historie und letzte Auswahl werden je Stammordner gespeichert und programmübergreifend verwendet.
- Nur der aktive TBL-Ordner und seine Unterordner sind als Such- oder Prüfverzeichnis zulässig. Beim Wechsel des Stammordners wird der Ressourcenkatalog vor dem Speichern neu erstellt.

## Ressourcenkatalog

Der gemeinsame lokale Katalog `resources.json` unter `%LOCALAPPDATA%\Signum Textfinder` erfasst FNT-, FN2-, FN3-, STN-, ORN- und BAU-Dateien mit relativen Pfaden, Dateigrößen, Änderungszeitpunkten und SHA-256-Prüfsummen.

- Beim Programmstart werden neue, geänderte und entfernte Ressourcen automatisch berücksichtigt. Unveränderte Dateien werden anhand von Pfad, Größe und Änderungszeitpunkt erkannt und nicht erneut gehasht.
- Ein fehlender, inkompatibler oder einem anderen Stammordner zugeordneter Katalog wird bei gültigem Stammordner neu aufgebaut, auch wenn die automatische Prüfung deaktiviert ist.
- Unter **Einstellungen → Ressourcenkatalog** lässt sich die automatische Prüfung deaktivieren. Die drei Anwenderprogramme zeigen dann einen dauerhaften Hinweis an. Änderungen am Ressourcenbestand können bis zur nächsten Aktualisierung unberücksichtigt bleiben.
- **Ressourcenkatalog neu erstellen** berechnet alle Prüfsummen erneut, unabhängig von der automatischen Prüfung. Änderungen am Stammordner müssen vorher gespeichert werden.
- Bei längeren automatischen Prüfungen erscheint nach 1,5 Sekunden eine Fortschrittsanzeige. Bei Lesefehlern bleibt der bisherige Katalog erhalten.

Der Katalog enthält zusätzlich erkannte Zeichentabellen der Signum-Schriften (Schema 4).

Die Ressourcen selbst werden bei der Katalogerstellung nicht verändert. Die internen Entwicklungswerkzeuge behalten ihren eigenen Ressourcendialog für Diagnosezwecke.

## Schriftbasierte Glyphenvalidierung

Für die historischen Dateiversionen `ABCD0350` und `ABCD0725` prüft die Glyphenvalidierung gespeicherte Zeichen anhand der Zeichentabellen eindeutig zugeordneter Signum-Schriften im passenden Ressourcenkatalog. Bekannte Zeichenersetzungen werden berücksichtigt. Nachweislich nicht darstellbare Zeichen werden bei der Zählung ausgeschlossen; ungeklärte Zeichen bleiben erhalten und können Warnungen auslösen. Ohne geeigneten Katalog bleibt die strukturbasierte Zählung unverändert. Die Textsuche verwendet weiterhin die ursprünglichen gespeicherten Zeichen. Dateien werden nicht verändert.

## Textcounter: identische Schriften

Der Textcounter fasst eindeutig zugeordnete Signum-Schriften mit identischen SHA-256-Prüfsummen automatisch zusammen, auch wenn ihre Dateinamen oder Verzeichnisse abweichen. Voraussetzung ist ein gültiger Ressourcenkatalog für den eingestellten Signum-Stammordner.

- Der bevorzugte Gruppenname stammt aus der geringsten Verzeichnistiefe; bei gleicher Tiefe werden die Pfadbestandteile alphabetisch verglichen.
- Gruppen zeigen den Schriftnamen ohne Pfad, sofern dieser eindeutig ist. Bei Namenskonflikten bleiben die Pfade sichtbar.
- Aufklappen zeigt die tatsächlich gezählten Originalnamen und relativen Pfade mit ihren Zeichenanzahlen. **Alle aufklappen / Alle zuklappen** wechselt zwischen beiden Ansichten.
- Die Sortierung gilt auch innerhalb jeder Gruppe. Die Gesamtzeichenanzahl bleibt unverändert.
- Nicht eindeutig zuordenbare Schriften bleiben einzeln; ohne passenden Katalog erfolgt keine Zusammenfassung. Auch nach einem Abbruch bleiben die bisherigen Zählergebnisse sichtbar.

## Sprachen und Übersetzungen

Die Programmoberfläche steht in Deutsch und Englisch zur Verfügung. Die Sprache lässt sich im gemeinsamen Einstellungsdialog ohne Neustart wechseln.

**Hinweis:** Die Übersetzungen aus dem Deutschen wurden mithilfe künstlicher Intelligenz (KI) erstellt und können sprachliche oder fachliche Fehler enthalten. Korrekturvorschläge sind willkommen und können über [GitHub Issues](https://github.com/ropaha/TB2-Textfinder/issues) gemeldet werden.

## Programmoberfläche

![Programmoberfläche des Signum Textfinders](images/screenshots/signum-textfinder-de.png)

## Starten

Voraussetzung: Windows und Python 3.10 oder neuer mit Tkinter.

1. Dieses Repository herunterladen oder klonen.
2. `Start_Signum-Textfinder.bat` doppelt anklicken.
3. Suchbegriff und Ordner auswählen und auf **Suchen** klicken.

Für den direkten Start des Python-Skripts werden keine zusätzlichen Pakete benötigt. Die Hauptprogramme benötigen das Paket `tb2/` im Projektordner.

## Windows-EXE herunterladen oder selbst erstellen

### Fertige EXE aus einem GitHub-Release

1. Unter [Releases](https://github.com/ropaha/TB2-Textfinder/releases) die gewünschte Version öffnen.
2. Unter **Assets** `Signum-Textfinder.exe`, `Signum-Textcounter.exe` oder `Signum-Analyzer.exe` herunterladen.
3. Die heruntergeladene EXE unter Windows starten. Eine Python-Installation ist dafür nicht erforderlich.

**Hinweis zu Microsoft Defender SmartScreen:** Windows kann beim Start einer heruntergeladenen EXE die Meldung **„Der Computer wurde durch Windows geschützt“** mit **„Unbekannter Herausgeber“** anzeigen. Die Programme sind derzeit nicht digital signiert. Außerdem können Browser Downloads als Dateien aus dem Internet kennzeichnen (Mark of the Web), wodurch Windows eine Reputationsprüfung auslöst. Eine solche Warnung bedeutet nicht automatisch, dass die Datei schädlich ist. Prüfe die Downloadquelle und führe nur Dateien aus, denen du vertraust.

#### Integrität der EXE-Dateien überprüfen (SHA-256)

GitHub stellt unter **Assets** für jede veröffentlichte EXE-Datei eine SHA-256-Prüfsumme bereit. Damit kannst du überprüfen, ob die heruntergeladene Datei mit der veröffentlichten Datei übereinstimmt.

**PowerShell:**

```powershell
Get-FileHash "C:\Pfad\Signum-Textfinder.exe" -Algorithm SHA256
```

**Alternativ über die Windows-Eingabeaufforderung (CMD):**

```cmd
certutil -hashfile "C:\Pfad\Signum-Textfinder.exe" SHA256
```

Vergleiche den ausgegebenen 64-stelligen Hexadezimalwert mit der auf GitHub angegebenen SHA-256-Prüfsumme (ohne das Präfix `sha256:`). Groß- und Kleinschreibung spielen dabei keine Rolle.

**Automatischer Vergleich mit PowerShell:**

```powershell
(Get-FileHash "C:\Pfad\Signum-Textfinder.exe" -Algorithm SHA256).Hash -eq "ERWARTETER-HASH"
```

- `True`: Die Prüfsummen stimmen überein.
- `False`: Die Prüfsummen stimmen nicht überein. Führe die Datei nicht aus.

**Hinweis:** Eine übereinstimmende Prüfsumme bestätigt die Integrität gegenüber der veröffentlichten Datei, ersetzt jedoch keine digitale Signatur.

### EXE lokal aus dem Quellcode erstellen

1. Auf der [Repository-Startseite](https://github.com/ropaha/TB2-Textfinder) **Code → Download ZIP** wählen und das ZIP entpacken (alternativ das Repository klonen).
2. Python 3.12 installieren (nur für den EXE-Build).
3. Im Projektordner den Unterordner `packaging` öffnen und die Datei `Build_EXE.bat` per Doppelklick starten. Dadurch werden alle drei Anwenderprogramme erstellt.
4. Beim ersten Lauf wird eine Internetverbindung benötigt, um die Build-Abhängigkeiten zu installieren.
5. Die fertigen Dateien liegen unter `dist\\Signum-Textfinder.exe`, `dist\\Signum-Textcounter.exe` und `dist\\Signum-Analyzer.exe`.

Die Build-Skripte verwenden eine lokale virtuelle Umgebung unter `.venv` mit Python 3.12. Eine vorhandene Umgebung mit einer anderen Python-Version muss vor dem Build umbenannt oder entfernt werden. Die Skripte installieren PyInstaller und erstellen eigenständige EXE-Dateien ohne zusätzliches Konsolenfenster.

**Warum lokal oft keine SmartScreen-Warnung erscheint:** Eine selbst erstellte EXE trägt normalerweise keine Internet-Downloadkennzeichnung. Das bedeutet jedoch **nicht**, dass sie automatisch sicherer ist. Je nach Windows-Konfiguration und Dateibehandlung kann auch bei lokal erstellten Dateien eine Sicherheitswarnung auftreten. Die Build-Skripte führen Python-Code aus und installieren Abhängigkeiten; verwende daher nur eine vertrauenswürdige Quelle.

Der manuelle GitHub-Actions-Test-Build stellt alle drei EXE-Dateien als gemeinsames Artefakt bereit. Der offizielle Release-Workflow veröffentlicht alle drei als einzelne Release-Assets. Negativtester und Regressionstester werden ab 2.0.0 nur als Python-Entwicklungswerkzeuge bereitgestellt. Frühere Releases bleiben unverändert. Alte EXEs in `dist` werden nicht automatisch gelöscht.

## Unterstützte Dateiformate

Siehe [Dateiformate und Dateiversionen](docs/signum-formats-de.md) für die unterstützten Kennungen, die Grenzen der Erkennung und den Export unbekannter Versionen. Historische Musteranalysen bleiben im Forschungsbereich erhalten.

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

`packaging/build.py` enthält die gemeinsame PyInstaller-Konfiguration für lokale Builds und beide GitHub-Workflows. `packaging/Build_EXE.bat` bleibt als einziger Build-Starter erhalten. Alternativ: `py -3.12 packaging/build.py all --local`; einzelne Ziele: `textfinder`, `textcounter`, `analyzer`. Mit `--dry-run` werden die Befehle ohne Build angezeigt.
