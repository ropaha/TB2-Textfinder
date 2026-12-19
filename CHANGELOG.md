# Changelog

Alle wesentlichen Änderungen an den Signum-Programmen werden hier dokumentiert.

Die Versionsnummer des Gesamtpakets ist unabhängig von den Programmversionen. Die Erkennung beruht auf empirisch untersuchten TB2-Dateien, nicht auf einer vollständigen offiziellen Formatspezifikation.

## [Unreleased]

- Einheitliche Signum-Dateinamen für Python-Programme (`Signum_`), BAT-Startdateien und Windows-EXEs (`Signum-`); Build, CI, Übersetzungen und Offline-Hilfe entsprechend angepasst. Bestehende Einstellungen und strukturbasierte Regressionstest-Referenzen bleiben verwendbar.

- Regressionstester: getrennte Speicherfunktionen für Referenz, Vergleichsbericht und Kompaktbericht mit datierten Dateinamensvorschlägen; aktueller Vergleichslauf kann ohne erneuten Scan als neue Referenz gespeichert werden. Präzise Hinweise beim Laden ungeeigneter JSON-Dateien; bestehende Referenzen werden nicht überschrieben.

- Gemeinsamer strukturbasierter Parser für elf Dateikennungen; Textsuche und Zeichenzählung verwenden gespeicherte Schriftzeilen statt globaler Mustererkennung. Historische Implementierungen und Tests bleiben im Forschungsbereich erhalten.
- Nicht vollständig lesbare Dokumente werden als Fehler oder Warnungen ausgewiesen, ohne unsichere Teilzählungen oder Suchtreffer.
- Textfinder, Textcounter und Analyzer melden unbekannte Dateiversionen und Dateiköpfe in einem gemeinsamen Dialog mit UTF-8-TXT-Export vollständiger Pfade, auch nach Abbruch.
- Oberfläche auf Deutsch und Englisch reduziert; Gettext-Architektur bleibt erhalten. Bisherige Sprachpräferenzen für entfernte Sprachen fallen auf Englisch zurück, sofern der Katalog verfügbar ist. Vollständigkeitsprüfung des englischen Katalogs und zweisprachige Offline-Hilfe.
- Ressourcenkatalog Schema 4 mit Zeichentabellen der Signum-Schriften; separater FNT.json-Export entfällt.
- Gemeinsame Glyphenvalidierung für ABCD0350 und ABCD0725 in Textcounter, Analyzer, Negativtester und Regressionstester. Nachweislich nicht darstellbare Zeichen werden nicht gezählt; die Textsuche behält Originalzeichen bei. Ungeklärte Fälle bleiben prüfbar.
- Lokaler Bestandsvergleich mit 14.611 Dateien: 42 neu sicher gezählte Dateien, 54 korrigierte Zeichen, unveränderte Zeilenzahlen bei den Erkennungskorrekturen und keine Erkennungsverluste. Regressionstester dokumentiert Glyphenvalidierung und Katalogprüfsumme.

- Textfinder: 106-Byte-Zeichen mit Marker `0x80` werden auch bei der normalen Suche und Ganzwortsuche erkannt.

- Infofenster: „Was ist neu?“ öffnet das lokale HTML-Changelog im Standardbrowser statt eines separaten Fensters.

## [2.5.0] – Release (2026-12-14)

- Gemeinsame Einstellungen in `settings.json`; automatische Migration der bisherigen `TB2-Textfinder.json` unter Beibehaltung der Originaldatei und unbekannter Einstellungen.
- Offline-Hilfe: vollständige deutsche und englische Screenshots, direkte Abschnittsnavigation, automatische Sprachkatalog-Kompilierung im Quellcode-Modus. Lokale Abnahme einschließlich EXE-Build und Offline-Test erfolgreich.
- Code-Review: gemeinsame Wortgrenzen, Abbruch der Ressourcenaktualisierung, robuste Fenstergrößenverwaltung und Support-Verbesserungen.

- Offline-Hilfe für Textfinder, Textcounter und Analyzer: Hilfe-Schaltfläche und F1, kontextbezogene Hilfe im Einstellungsdialog, deutsche und englische Anleitungen mit Sprachfallback, gemeinsame CSS-Datei und lokale Screenshots. HTML-Erzeugung beim EXE-Build bzw. bei jedem Aufruf aus dem Quellcode. Die Hilfe benötigt keine Internetverbindung.

- Dateivorschau: JPG-Skalierung bei Größenänderungen um 150 ms entprellen; ausstehende Skalierung bei Dateiwechsel und Fensterschließung abbrechen. Originalbildqualität bleibt erhalten. Automatisierter Timer-Test und lokale Prüfung von Größenänderung, Maximierung und Entwurfswechsel erfolgreich.

- Code-Review Runde 4: GUI-unabhängige Einstellungs- und Ressourcenmodule durch verzögerten Tkinter-Import; robuste Babel-Extraktion dynamischer Übersetzungstexte im Regressionstester; Dateivorschau liefert auch bei unerwarteten JPG-Ladefehlern ein Ergebnis.
- Automatisierte Tests für Importe ohne Tkinter und simulierten MemoryError beim JPG-Laden. CI und lokale Funktionsprüfung erfolgreich; Bestandsvergleich gegen 2.4.0 mit 14.551 Dateien, drei bekannten neuen Dateien, bekannter GROTESK5V2-Korrektur, null unerwarteten Zählabweichungen, null Ressourcenänderungen und null Ordnerfehlern.

- Gemeinsame Verzeichnisverwaltung für alle fünf Programme: verbindlicher Signum-Stammordner, daraus abgeleiteter TBL-Ordner und bis zu zehn zuletzt verwendete Unterordner je Stammordner. Migration vorhandener Einstellungen; Auswahl auf den aktiven TBL-Baum begrenzt.
- Lokalisierter Willkommensdialog bei fehlendem oder ungültigem Stammordner; beim Wechsel des Stammordners wird der Ressourcenkatalog vor dem Speichern neu aufgebaut, auch bei deaktivierter automatischer Prüfung. Interne Ressourcendialoge verwenden den gemeinsamen Stammordner.
- Automatisierte Tests für Verzeichnisvalidierung, Migration und getrennte Historien; lokale Funktionsprüfung einschließlich Stammordnerwechsel und Ersteinrichtung, CI erfolgreich.

- Gemeinsame Fenstergrößenverwaltung für alle fünf Programme, Vorschau, Analyzer-Detailansicht und Einstellungsdialog. Letzte normale Fenstergröße pro Fenster speichern; Mindestgrößen und Monitorzentrierung bleiben erhalten.
- Option „Letzte Fenstergröße merken“ unter Allgemein, standardmäßig aktiv, in allen sieben Sprachen. Bei deaktivierter Option geöffnete Fenster überschreiben gespeicherte Größen auch nach Reaktivierung nicht. Automatisierte Validierungs- und Sitzungstests sowie lokale Funktionsprüfung.


- Textfinder und Negativtester: variable EVA2NEU-Konturdatensätze (ABCD0853) mit der bestehenden Parser-Erkennung unterstützen, einschließlich Teilwort- und Ganzwortsuche sowie JPEG-Segmentierung.
- Synthetische Suchtests und erfolgreiche lokale Gegenprobe. Bestandsvergleich gegen 2.4.0: 14.551 Dateien, drei neue Dateien, ausschließlich die bereits bekannte GROTESK5V2-Korrektur, keine unerwarteten Zähl- oder Ressourcenabweichungen und keine Ordnerfehler.

- Parser: variable Glyphenabstände in GROTESK5V2 (ABCD0854) einschließlich zusätzlicher Konturdaten und verkürztem letztem Datensatz erkennen. Bei fehlgeschlagener erweiterter Erkennung bleibt die Teilerkennung mit Warnhinweis erhalten.
- Synthetischer Regressionstest für gemischte Datensatzlängen; Signum-Gegenprobe mit 122 Zeichen in vier vollständigen Zeilen. Bestandsvergleich gegen 2.3.0: 14.548 Dateien, genau eine erwartete Ergebnisänderung, keine weiteren Ergebnisabweichungen und keine Ordnerfehler.

- Textfinder und Negativtester: nicht modale Dateivorschau über **Vorschau** mit Schrift und Text, automatischer Aktualisierung bei Auswahlwechsel, dynamischen Spaltenbreiten und Öffnen des angezeigten Entwurfs.
- JPG-Entwurfsvorschau mit proportionaler Skalierung, automatischer Reiterauswahl bei fehlendem Text oder kurzen Fragmenten, Hinweisen bei fehlendem, nicht lesbarem oder möglicherweise veraltetem JPG und reiterbezogenen Textwarnungen. Pillow als Entwicklungs- und Build-Abhängigkeit ergänzt.
- Hintergrundverarbeitung mit bestehendem Textcounter-Parser, CP850-Dekodierung und Signum-Leerzeichen (0xFA); Hinweise bei unsicherer Erkennung. Such- und Zähllogik unverändert.
- Übersetzungen in allen sieben Oberflächensprachen und automatisierte Tests für Dekodierung und Parser-Anbindung. Praxistest aller 47 Teilworttreffer der Referenzsuche ohne beobachtete Textauffälligkeiten; lokaler EXE-Build und Windows EXE Test-Build erfolgreich.

- Ergänzende Tests für JPG-Laden, Skalierung und Fragmentgrenze; lokale GUI-Tests in Textfinder und Negativtester, CI, lokaler EXE-Build und Windows EXE Test-Build erfolgreich.

## [2.4.0] – Release (2026-12-12)

- Gemeinsame Validierung der Signum-Stamm- und TBL-Ordner bei Auswahl und Verarbeitung.
- Ressourcenkatalog mit zentraler Schemaversion 3, inkrementeller Aktualisierung anhand von Pfad, Größe und Änderungszeitpunkt sowie vollständigem Neuaufbau bei fehlendem oder inkompatiblem Katalog.
- Automatische Ressourcenprüfung beim Programmstart, verzögerte Fortschrittsanzeige, abschaltbare Prüfung mit dauerhaftem Hinweis in den Anwenderprogrammen und manuellem Neuaufbau in den gemeinsamen Einstellungen.
- Atomare Katalogspeicherung; bisheriger Katalog bleibt bei Lesefehlern erhalten. Neue Hinweise in allen sieben Oberflächensprachen.
- Praxistest gegen 2.3.0: 14.548 Dateien, 624.135 Zeichen, 60.666 Zeilen, keine Text- oder Ressourcenabweichungen und keine Zugriffsfehler. Windows-EXE-Test-Build erfolgreich.

- Textcounter: automatische Zusammenfassung eindeutig zugeordneter Schriften anhand identischer SHA-256-Prüfsummen; bevorzugter Name nach Verzeichnistiefe und alphabetischen Pfadbestandteilen.
- Hierarchische Ergebnisliste mit eindeutigen verkürzten Gruppennamen, vollständigen Originaleinträgen, dynamischem Auf-/Zuklapp-Button und Sortierung innerhalb der Gruppen. Parser und Rohzählung unverändert.
- Automatisierte Tests für Gruppierung, Namenskonflikte und Priorisierung; lokale GUI-Praxistests einschließlich Abbruch sowie lokaler EXE-Build und GitHub Windows EXE Test-Build erfolgreich.

- Gemeinsamer Meldedialog in den drei Anwenderprogrammen mit GitHub-Issue-Vorlage und privater Support-E-Mail; Programmversion, Branch, Commit, Windows- und registrierte SignumNext-Version werden automatisch in die E-Mail übernommen. Datenschutz-Hinweise und zweisprachige Dokumentation ergänzt. Praxistest mit Brave und Gmail erfolgreich.
- Automatisierte Tests für Registry-Abfrage, Fehlerfälle und Mailto-Kodierung ergänzt.

- Manueller Windows-Beta-Release-Workflow für externe Tests mit automatisierter Prüfung, temporärer Beta-Version, Quellcommit-Zuordnung und separater Veröffentlichung als Pre-Release. Ablauf und ausstehender erster Praxistest in `docs/beta-release.md` dokumentiert.

## [2.3.1] – Release (2026-12-11)

- Textfinder: Ganzwortgrenzen bei Suchbegriffen mit Satzzeichen sowie bei einzelnen Zeichen in UTF-16LE und bekannten Glyphenstrukturen korrigiert.
- Ganzwortsuche: Bytepositionen bei UTF-8 und UTF-16LE inkrementell berechnet, um wiederholte Kodierung langer Textpräfixe zu vermeiden.
- Einheitlicher Suchpfad für Kandidatenprüfung, Ganzwortfilter und JPEG-Überspringen; JPEG-Bereiche werden je Suchaufruf nur einmal ermittelt.
- Einheitliche Abbruchbedienung über die Startschaltflächen der Anwenderprogramme und des Regressionstesters; Hauptfenster starten in ihrer jeweiligen Mindestgröße.
- Gemeinsame Glyphenprofile und Validatoren in `tb2/glyphs.py` ausgelagert; redundante Musterprüfungen zusammengeführt. Regressionstester erfasst die Prüfsumme des neuen Moduls.
- Automatisierte Grenzfall- und Differenztests erweitert; Ruff prüft zusätzlich ungenutzte Importe und die Importposition. Veralteten JPEG-Benchmark V2 entfernt und dokumentbezogene Test- und Benchmarknamen neutralisiert.
- README-Dateien: lokale EXE-Builds, pytest-Aufruf, SHA-256-Prüfung der Release-Dateien und Beiträge KI-gestützter Entwicklung dokumentiert.
- Ganzwortsuche: Glyphenkandidaten über strukturelle Marker eingegrenzt; synthetische Benchmarks zeigen deutliche Verbesserungen bei vielen Teilworttreffern. Kein kontrollierter Geschwindigkeitsnachweis für den Gesamtbestand.
- Einzelne Nicht-ASCII-Wortzeichen: gültige UTF-8-Fortsetzungsbytes nicht als eigenständige Klartextzeichen interpretieren; bestehende Kandidatenprüfung bleibt erhalten.
- Unbenutzte Dateisuchfunktion entfernt, feste Glyphenprofile zentral definiert; Performance-Regressionstest prüft relative CPU-Zeit statt eines festen Wandzeitlimits.
- Analyzer: Mindesthöhe erhöht und untere Schaltflächen beim Verkleinern des Fensters priorisiert.
- Abschließender Praxistest gegen 2.3.0: 14.548 Dateien, 624.135 Zeichen, 60.666 Zeilen; keine Zähl- oder Ressourcenabweichungen. Die Ergebnisse gelten für den geprüften Bestand.

## [2.3.0] – Release (2026-12-10)

- Textfinder: verbesserte Ganzwortsuche an Glyphengrenzen und bei UTF-16LE; gemischte Groß-/Kleinschreibung in Klartext wird in den unterstützten Suchkodierungen berücksichtigt.
- Anwenderprogramme verwenden ausschließlich die JPEG-überspringende Suche; interne Entwicklungswerkzeuge behalten ihre Suchmodi.
- Textfinder: unerwartete Fehler einzelner Dateien werden gemeldet, ohne den gesamten Suchlauf abzubrechen.
- Einheitliche Ordnerbeschriftungen und Sicherheitsabfrage beim Verwerfen geänderter Einstellungen.
- GUI-unabhängiger Suchkern, gemeinsame Glyphenprofile und strukturelle Funktions- und Profilnamen; historischer Kontext bleibt dokumentiert.
- Praxistest: 14.548 Dateien, 624.135 Zeichen, 60.666 Zeilen; keine Abweichungen in den 14.542 Referenzdateien oder deren Ressourcenprüfung. Analyzer ohne neue Auffälligkeiten. Referenzsuchen mit 17 Ganzwort- und 47 Teilworttreffern erfolgreich; gemischte Klartextsuche im Gesamtbestand rund 15 % langsamer (nicht kontrollierter Laufzeitvergleich). Keine Garantie für andere Bestände.

## [2.2.0] – Release (2026-12-03)

- Alle fünf Programme unterstützen Deutsch, Englisch, Dänisch, Französisch, Italienisch, Niederländisch und Polnisch. Dynamischer Sprachwechsel ohne Neustart; vorhandene Eingaben und Ergebnisse bleiben erhalten.
- Gemeinsamer Einstellungsdialog und programmübergreifend gespeicherte Einstellungen; redundante Bedienelemente aus den Hauptfenstern entfernt.
- Signum Analyzer: optionale lokale Ressourcenprüfung mit gruppierter Ergebnisanzeige und Unterscheidung fehlender und nicht prüfbarer Ressourcen.
- Gemeinsame Ressourcenpfad-, Zeichen-, JPEG- und GUI-Hilfsfunktionen; sprachabhängige Zahlen- und Datumsdarstellung bei unveränderten internen Datenformaten.
- Automatisierte gettext-Katalogprüfung und Kompilierung für CI und Windows-Builds; Hinweis auf mögliche Fehler in KI-gestützten Übersetzungen in beiden README-Dateien.
- Praxistest DE/EN: 14.542 Dateien, 623.985 Zeichen, 60.650 Zeilen, keine Text- oder Ressourcenabweichungen. GUI-Tests aller fünf Programme, gemeinsame Einstellungen, CI und drei Anwender-EXEs erfolgreich geprüft. Keine Garantie für andere Bestände.

## [2.1.0] – Release (2026-12-02)

- Neues Anwenderprogramm Signum Analyzer: lokale Bestandsanalyse, Dateiversionsstatistik, offene Prüffälle und dauerhaft gespeicherte manuelle Prüfentscheidungen mit Filter.
- Erweiterte historische Schriftprofile einschließlich BRUSH, EVA2NEU, EVA4, KAPTALIS, CLASSICA BOLD, GROTESK1 und Bronzevarianten sowie Einzelzeichenprofile für PAPE und RUSTIKAL.
- Einheitliche Programmnamen; lokaler Build und GitHub-Workflows für drei Anwender-EXEs.
- Praxistest: 14.542 Dateien, 623.985 Zeichen, 60.650 Zeilen (+1.139 Zeichen und +173 Zeilen gegenüber 2.0.1), keine offenen Analyzer-Prüffälle nach manueller Kontrolle. Regressionstest ohne Erkennungsverluste; zusätzliche Zählung in Signum bestätigt. Keine Garantie für andere Bestände.

## [2.0.1] – Release (2026-12-01)

- Textcounter: kurze Schriftnamen (z. B. G4) anhand validierter 106-Byte-Strukturen erkennen; Verzeichnispfade akzeptierter Schriften erhalten, damit gleichnamige Schriften unterscheidbar bleiben.
- Textcounter: historische Schriftbezeichnungen und überlappende Schriftkandidaten anhand untersuchter Binärstrukturen korrigiert; TrueType-Schriftzuordnung verbessert. Signum-Gegenproben bestätigen ausgewählte Korrekturen.
- Regressionstester: Ressourcenprüfung auf alle Dokumente erweitert, validierte Schriftreferenzen wiederverwendet, Systemschriften separat als ungeprüft ausgewiesen. Längenbegrenzte Pfadsuche vermeidet unbeschränkte Regex-Läufe in Binärdaten; explizite Ressourcenpfade werden als Windows-1252 dekodiert.
- Regressionstester: Ressourcen- und Ergebnisfunktionen während laufender Scans deaktiviert.
- Abschließender Referenzvergleich im lokalen Testbestand: 14.542 Dateien, 622.846 Zeichen, 60.477 Zeilen, keine Text- oder Ressourcenabweichungen und keine Ordnerfehler. 28.059 Ressourcenreferenzen eindeutig gefunden, 71 nicht im Katalog, 24 mehrdeutig, 145 Systemschriftreferenzen ungeprüft. 89 Dateien bleiben zur Prüfung; diese Ergebnisse sind keine Garantie für andere Signum-Installationen.


- Ressourcenprüfung im Negativtester und Regressionstester: lokale Katalogauflösung, SHA-256-identische Kopien, manuell bestätigte Schriftreparatur ohne Überschreiben und separater Ressourcenvergleich für Prüfen/Ressourcen. Anzeige aller Referenzen optional; automatisierte Vergleichstests. Praxistest: fehlende ATOS.BAU erkannt, keine Textabweichungen.
- Textcounter: STRASSACKER\\SCHWERE BLOCK_1 und ANTIQUA PARABEL_1 erkannt; drei zusätzliche gezählte Dateien, 125 Zeichen und 13 Zeilen. Regressionstest: 14.540 Dateien, 622.810 Zeichen, 60.468 Zeilen.
- CI: Python 3.14 ergänzt.

- Hochauflösendes Windows-Programmsymbol mit sieben Größen (16–256 Pixel); Build prüft eingebettete Icon-Auflösungen.

- Textcounter: Weitere historische 98-Byte-Schriftstrukturen für EVA2NEU, ANGIE-REGULAR und ANTIQUA PRISMA erkannt. Regressionstest mit 14.540 Dateien: drei neu erkannte Dateien, 14 korrigierte Zählungen, 382 zusätzliche Zeichen und 20 zusätzliche Zeilen; Sollwerte in Signum bestätigt.

## [2.0.0] – Release (2026-11-27)

- Textcounter: ABCD0854-Schriftprofile für EVA2NEU, KAPTALIS und ANTIQUA PARABEL; Erkennung historischer 613-Byte-Ressourcenblöcke auch nach eingebetteten JPEG-Objekten. Schriftlose Ressourcendokumente werden nicht mehr als unsicher gezählt. Automatische Format- und Negativtests ergänzt. Dateiweiser Regressionstest mit 14.540 unveränderten Dateien: 7 neu gezählte Schriftdateien, 23 zusätzliche Ressourcendateien, 95 verbleibende Prüffälle, keine Regressionen; 622.303 Zeichen und 60.435 Zeilen.

- Metadatenanalyse für TB2/TBL: Dateiversion sowie bei ABCD1114 erzeugende Programmversion und Programmname. Versionsstatistik im Regressionstester, Versionsfilter und Metadatenberichte im Negativtester, gefilterter Diagnose-ZIP-Export mit optionaler SHA-256-Deduplizierung. Zentrierte Dialoge und eindeutige JSON-Exportbeschriftungen. Das Format-Feld bleibt vorerst unbekannt.

- Textcounter: sechs anhand von Signum bestätigte Schriftformatvarianten (LUCIDA CALLIGRAPHY, CG TIMES (W1), KAPTAL2, SCHWERE BLOCK, EVA4, LAPIDAR1). Eigenes Lucida-98-Profil für zusätzliche Glyphenmarker. Regressionstest im bereinigten Bestand mit 14.540 Dateien: 25 neu erkannte Dateien, 125 verbleibende Prüffälle, 621.640 Zeichen und 60.393 Zeilen. 

- Negativtester nach `tools/` verschoben, mit eigenem Batch-Starter. Negativtester und Regressionstester sind interne Python-Entwicklungswerkzeuge; lokale Builds und zukünftige Releases enthalten nur Textfinder und Textcounter als EXE. Beide Werkzeuge bleiben in der CI-Syntaxprüfung enthalten.

## [1.9.3] – Release (2026-11-26)

- Gemeinsame TB2/TBL-Dateisuche in `tb2/scanner.py` für alle vier Programme, mit bisherigen Link-Regeln, Abbruch, Fehlerbehandlung und automatischen Scanner-Tests. Vollständiger Regressionstest ohne Abweichungen.

- Continuous Integration: automatische Syntax- und Unit-Tests unter Windows mit Python 3.10, 3.11 und 3.12 sowie Ruff-Codeanalyse unter Ubuntu.

- GUI-unabhängiger Zeichenzählkern in `tb2/counter.py`; gemeinsame Leerzeichenkonstante, entfallener GUI-Hidden-Import und ergänzte Parser-Prüfsummen. Regressionstest mit 28.762 Dateien ohne Abweichungen.

- Gemeinsame Info-, Lizenz-, Changelog- und Zugriffsdialoge sowie zentrale Zahlenformatierung für alle vier Programme; bisherige Dialoggestaltung bleibt erhalten.

- Codepflege: kompatible Junction-Abfrage, korrigierter PyInstaller-Hidden-Import, Python-Setup vor Versionsprüfung, unveränderlicher Export-Snapshot und kleinere GUI-/Build-Korrekturen.

- Textcounter: zusätzliche EVA2NEU-, EVA2NEU V1.1- und PRÄGNANT-Formate; Regressionstest mit 28.762 Dateien, 63 neu erkannten Dateien und 273 verbleibenden Prüffällen.

- Regressionstester: optionaler lokaler Ressourcenkatalog für FNT, FN2, FN3, ORN, BAU und STN mit SHA-256, Fortschrittsanzeige, Anzahl unterschiedlicher Inhalte und JSON-Export (Schema 2, Schema 1 weiterhin lesbar).

- Textcounter: Erweiterte historische 98-Byte-Schriftformate für EVA4, GROTESK3, PRÄGNANT und SCHWERE BLOCK; 264 weitere Dateien erkannt, 336 verbleibende Prüffälle im Referenzbestand.

- Einheitliche alternierende Hintergrundfarben in den Ergebnislisten aller vier Werkzeuge; Textcounter-Gesamtzeile hellblau und fett hervorgehoben.

- Textcounter: Die Gesamtzahl der erkannten Zeichen steht unabhängig von der Sortierung in der ersten Ergebniszeile.

- Windows-EXE-Builds enthalten automatisch Versionsressourcen mit Dateibeschreibung, Produkt- und Dateiversion, Copyright, Sprache sowie Branch- und Commit-Informationen.

- Textcounter: erweiterte 98-Byte-Erkennung für EVA12, TrueType-Schriften, ANTIQUA PRISMA und EK. Regressionstest mit 28.762 Dateien: 114 zusätzliche Dateien erkannt, 600 verbleibende Prüffälle, vier manuelle Stichproben bestätigt.

- Alle vier Programme zeigen Entwicklungsbranch im Fenstertitel sowie Branch und Commit im Info-Fenster; EXE-Builds enthalten die Build-Identität.

- Regressionstester erlaubt nach Sicherheitsabfrage Vergleiche zwischen unterschiedlichen Quellordnern anhand relativer Dateipfade; getrennte Fehlermeldungen für inkompatibles JSON-Schema und abweichenden Suchmodus.

- Regressionstester zeigt den aktuellen Vorgang (Referenzerstellung oder Vergleich mit Referenzversion und Dateiname) dauerhaft oberhalb des Fortschrittsbalkens an.

- Exportordner unabhängig vom Suchordner speichern; Regressionstester merkt sich auch den Ordner erfolgreich geöffneter Referenzen. Schreibfehler werden protokolliert; zusätzliche Unit-Tests für die Ordnereinstellungen.

### Oberfläche und Bedienung
- Textfinder und Negativtester: manuell angepasste Spaltenbreiten bleiben erhalten; im Negativtester auch beim Filtern, Ignorieren und Aufheben.

### Textcounter
- Zusätzliche Schriftstrukturen für BREITNUT, EHRFRIED und FUTURA BOLD CONDENSED BT (TrueType).
- Validierte Textstrukturen erhalten Vorrang vor überlappenden falschen Schriftkandidaten (z. B. OnActivate).
- Regressionstest im Schnellmodus gegen 1.9.1: 28.762 Dateien, 67 neu erkannt, 166 veränderte BREITNUT-Zählungen, keine Erkennungsverluste bei unveränderten Originaldateien. 714 Dateien bleiben zu prüfen; zwei Originaldateien wurden verändert. Stichproben in Signum bestätigen die geprüften Zählungen.


## [1.9.2] – Release

- Build-Skripte nach `packaging/` verschoben; `build/` bleibt für temporäre Artefakte reserviert.
- Benchmarks und ihre Starter in `benchmarks/` ausgelagert; Modulnamen im Paket `tb2/` vereinfacht.
- `.editorconfig` und `pyproject.toml` für Entwicklungswerkzeuge ergänzt; zentrale Programmversion unverändert.

- Gemeinsame Python-Module in das Paket `tb2/` verschoben; Versionsworkflow unter `tools/`.

- Zentrales Buildsystem in `packaging/build.py` für alle drei Programme; lokaler Batch-Starter und beide GitHub-Workflows verwenden dieselbe Konfiguration. Frische Build-Ausgaben werden vor Übernahme geprüft.

### Build und Release
- Windows-Test-Build und offizieller Release-Workflow bauen, prüfen und veröffentlichen nun alle drei EXE-Dateien; Regressionstester bleibt internes Python-Werkzeug.

### Erkennung und Werkzeuge
- Gemeinsame Mustererkennung in `tb2/muster.py`; zusätzliche historische Glyphenstrukturen und Ressourcenvarianten.
- Textcounter mit Zeichen- und Zeilenzählung je Schriftart, ohne Leerzeichen; eigener Windows-Build.
- Negativtester mit Textfinder- und Textcounter-Prüfung, Ergebnisfiltern und begrenztem Diagnose-ZIP samt TXT-Bericht.
- Regressionstester mit JSON-Referenzen, Datei- und Zeichenfolgen-Prüfsummen, Modulprüfsummen und kompaktem Vergleichsbericht.

### Einstellungen und Datensicherheit
- Gemeinsame JSON-Einstellungen unter `%LOCALAPPDATA%\Signum Textfinder`: Suchordner, Suchoptionen und Exportordner.
- Zentrale `TB2-Ignore.json` mit Dateipfaden und SHA-256-Prüfsummen. Bestehende `ignore.txt` werden einmalig eingelesen und nicht verändert; geänderte Dateien werden erneut zur Prüfung angeboten.
- Ignorierverwaltung schreibt nicht mehr in den Signum-Datenbestand.

### Praxistests
- Nach dem strukturellen Refactoring: Start aller drei Programme und des Regressionstesters, Unit-Tests, lokaler EXE-Build und GitHub-Test-Build erfolgreich.
- Regression im Schnellmodus: 28.762 Dateien, 1.189.437 Zeichen, 116.418 Zeilen, keine Abweichungen zur neuen Referenz; 780 Dateien bleiben zu prüfen.
- Einstellungsverwaltung, Migration, Ignorieren/Aufheben, Prüfsummencheck, TXT/ZIP-Export und lokaler EXE-Build unter Windows erfolgreich praktisch getestet.

## [1.9.1] – Release

### Wartung und Releases
- Vorbereitung von **1.9.1-dev** als Test- und Wartungsrelease ohne neue Programmfunktionen.
- Test des manuellen GitHub-Actions-Release-Workflows für die nächste offizielle Veröffentlichung.

## [1.9.0] – Release

### Versionierung und Releases
- Einheitliche Versionsregel für beide Programme: Entwicklungsstände mit **-dev** (Entwicklungsstand **1.9.0-dev** vor diesem Release), veröffentlichte Versionen ohne Suffix. Test- und Release-Builds prüfen die Versionskonvention; der Release-Vorbereitungsschritt entfernt das Suffix und übernimmt den unveröffentlichten Changelog-Abschnitt. Kein automatischer Merge oder Release.
- Das Infofenster zeigt bei Entwicklungsversionen auch die unveröffentlichten Änderungen an.

### Oberfläche und Bedienung
- Beide Programme: Arbeitsfunktionen wieder in **einer einzigen Schaltflächenzeile**, während **Info** und **Programm beenden** rechtsbündig unter der Trefferliste bleiben. Die Speichern-Schaltfläche heißt platzsparend **TXT speichern …**.
- Beide Programme: **Info** und **Programm beenden** sind jetzt als separate, rechtsbündige Schaltflächen **unterhalb der Trefferliste** angeordnet. Die oberen Aktionszeilen enthalten nur noch Such- und Ergebnisfunktionen.
- Beide Programme: Schaltflächen auf zwei übersichtliche Aktionszeilen verteilt, damit **Programm beenden** und **Zugriffsprobleme** bei der bisherigen Standardfensterbreite nicht abgeschnitten werden. Hauptaktionen stehen oben, weitere Aktionen darunter.
- Beide Programme: **Programm beenden** als zusätzliche Schaltfläche. Das Windows-Fensterkreuz und die Schaltfläche schließen im Leerlauf sofort; während einer Suche/Prüfung erscheint eine Sicherheitsabfrage. Bei Bestätigung wird der laufende Vorgang kontrolliert abgebrochen und das Fenster nach Ende der Hintergrundarbeit geschlossen, bei Ablehnung läuft alles weiter.
- Textfinder: **Suchen** ist nur aktiv, wenn sowohl **Gesuchter Text** als auch **Ordner** ausgefüllt sind. Änderungen an beiden Feldern aktualisieren den Button unmittelbar; während einer laufenden Suche bleibt der Abbruch möglich.
- Textfinder: Verzeichnissuche läuft jetzt ebenfalls **im Hintergrund** und kann bereits beim Einsammeln der TB2-/TBL-Dateien abgebrochen werden. Die Oberfläche zeigt den Suchfortschritt, überspringt Windows-Junctions und bietet bei tatsächlich nicht lesbaren Verzeichnissen den Button **Zugriffsprobleme (Anzahl)** direkt hinter **Suchen** mit scrollbareren Details. Bestehende Suchmodi und Trefferverarbeitung bleiben unverändert.
- Negativtester: Zugriffsprobleme erscheinen nach der Prüfung nicht mehr als blockierende Warnmeldung. Stattdessen zeigt ein kompakter Button **Zugriffsprobleme (Anzahl)** direkt hinter **Ordner prüfen** in der oberen Schaltflächenleiste bei Bedarf ein scrollbareres Detailfenster mit allen betroffenen Pfaden und Fehlermeldungen. Beim Start einer neuen Prüfung oder beim Leeren wird der Hinweis zurückgesetzt.
- Negativtester: Auch das **Einsammeln der TB2-/TBL-Dateien** und das Einlesen der Ignorierlisten laufen jetzt im Hintergrund. Die Oberfläche bleibt während großer Verzeichnissuchen bedienbar; **Prüfung abbrechen** wirkt bereits in dieser Phase. Fortschrittsmeldung mit Anzahl durchsuchter Ordner und gefundener Dateien, Warnung bei übersprungenen Verzeichnissen oder nicht lesbaren Ignorierlisten; Windows-Junctions werden nicht rekursiv verfolgt.
- Negativtester: **Ordner prüfen** wechselt während der Analyse zu **Prüfung abbrechen**. Der Abbruch erfolgt nach der laufenden Datei; bereits erkannte Auffälligkeiten bleiben als Ergebnisse erhalten. Die Statuszeile zeigt den Abbruch sowie die Anzahl tatsächlich geprüfter Dateien.
- Negativtester: eigenes **Infofenster** im Stil des Textfinders mit dem bisherigen Erklärungstext sowie **Was ist neu?**, **GitHub**, **MIT-Lizenz** und **Schließen**. Der Erklärungstext unter der Trefferliste entfällt und gibt Platz frei.
- Textfinder und Negativtester: **Suchen** bzw. **Ordner prüfen** wird erst mit ausgefülltem Ordnerfeld aktiviert; **Leeren** nur bei vorhandenen Ergebnissen. Laufende Such-/Prüfvorgänge behalten ihre bisherigen Bedienregeln.
- Negativtester: Mehrere markierte Dateien können gemeinsam ignoriert oder wieder freigegeben werden, wenn alle denselben Ignorierstatus besitzen; bei gemischtem Status bleibt der Button deaktiviert. Die `ignore.txt` wird je betroffenem Ordner aktualisiert, Mehrfachauswahl nach dem Aktualisieren beibehalten. **Datei öffnen** bleibt auf genau eine Auswahl beschränkt.
- Negativtester: Die Statuszeile zeigt für **Fragmente**, **vermutlich ohne Text**, **leere Dateien** und **Lesefehler** jeweils die Anzahl ignorierter Einträge in Klammern (z. B. `14 Fragmente (9 ignoriert)`). Nach Ignorieren oder Aufheben wird die Zusammenfassung sofort aktualisiert.
- Negativtester: Startfenster von 1000 × 650 auf 900 × 560 Pixel verkleinert (Mindestgröße 800 × 480); Filterauswahl kompakter gestaltet.
- Negativtester: Ergebnisliste und beide Scrollleisten in einem gemeinsamen Rahmen angeordnet, sodass die Scrollleisten direkt an der Liste sitzen.
- Negativtester: Alle drei Ergebnisspalten (**Status**, **Dateipfad**, **Hinweis**) passen sich nach der Analyse und nach jedem Filterwechsel an die sichtbaren Inhalte an; lange Einträge bleiben horizontal scrollbar.
- Info-Fenster des TB2-Textfinders: **„Was ist neu? / Versionsverlauf“** öffnet ein natives, scrollbareres Fenster mit dem lokal eingebundenen Changelog (offline).
- Die Schaltflächen **Was ist neu?**, **GitHub**, **MIT-Lizenz** und **Schließen** sind platzsparend in einer Zeile angeordnet.
- Info-, Versionsverlauf- und Lizenztext verwenden einheitlich die Tk-Standardschrift statt unterschiedlicher Text-Schriften.
- Das Changelog zeigt nur veröffentlichte Einträge bis einschließlich der installierten Version; unveröffentlichte und neuere Einträge werden ausgeblendet.
- Lokale BAT-Builds und beide GitHub-Actions-Builds binden `CHANGELOG.md` in die EXE-Dateien ein.
- Info-Fenster wieder kompakter gestaltet.
- **Windows-Praxistest steht noch aus.** Such- und Erkennungslogik unverändert.

## [1.8.8] – 2026-11-19

### Build-Automatisierung
- GitHub Actions: Manuell startbarer Windows-Test-Build für beide EXE-Dateien ergänzt und erfolgreich unter Windows getestet.
- Die EXE-Dateien stehen als gemeinsames Workflow-Artefakt 14 Tage zum Download bereit.
- Separater Release-Workflow ergänzt, der bei Veröffentlichung eines GitHub-Releases beide EXE-Dateien aus dem Release-Tag baut und als Release-Assets hochlädt.
- Der automatische Release-Upload ist noch nicht praktisch getestet; erster Test mit Release 1.8.8 vorgesehen.
- Programmversionen von TB2-Textfinder und TB2-Negativtester auf 1.8.8 angehoben. Keine Änderungen an der Suchlogik.

## [1.8.7] – 2026-11-19

### Oberfläche und Bedienung
- Im Info-Fenster des TB2-Textfinders die Schaltfläche **„GitHub-Projekt öffnen“** ergänzt. Sie öffnet das öffentliche Projekt-Repository im Standardbrowser.
- Gemeinsames Modul `tb2_window_position.py` zur Fensterzentrierung ergänzt, ohne zusätzliche Python-Abhängigkeiten.
- Hauptfenster von TB2-Textfinder und TB2-Negativtester werden auf dem Monitor unter dem Mauszeiger zentriert. Info- und MIT-Lizenzfenster werden über ihrem jeweiligen Elternfenster positioniert; der nutzbare Monitorbereich wird berücksichtigt.
- Startgröße des TB2-Textfinders von **940 × 600** auf **800 × 520 Pixel** reduziert; Mindestgröße **720 × 420 Pixel** unverändert.
- Spalte **„Dateipfad“** in der Trefferliste passt ihre Breite an die gefundenen Pfade an; bei kurzen Inhalten wird unnötiges horizontales Scrollen vermieden. Die Anpassung erfolgt auch bei Teilergebnissen nach einem Suchabbruch.
- Trefferliste und Scrollleisten in einen eigenen Layout-Rahmen verschoben. Die vertikale Scrollleiste liegt direkt an der Liste; die horizontale befindet sich unmittelbar darunter.
- Gemeinsames Modul `tb2_app_identity.py` ergänzt: eigene Windows-Anwendungskennungen für Textfinder und Negativtester sowie ausdrückliche Zuweisung von `logo.ico` als Tkinter-Fenstersymbol.
- Windows-Taskleistenicon korrigiert: Zusätzlich werden `ICON_SMALL` und `ICON_BIG` über `WM_SETICON` am Tkinter-Fenster und dessen Windows-Wrapper gesetzt. Das behebt das zuvor angezeigte blaue Tkinter-Standardsymbol.

### Praxistests und Hinweise
- GitHub-Schaltfläche unter Windows erfolgreich getestet.
- Fensterzentrierung auf einem Monitor erfolgreich getestet; Mehrmonitorbetrieb noch nicht praktisch geprüft.
- Dynamische Spaltenbreite, kompaktere Startgröße und bündige Scrollleisten unter Windows erfolgreich getestet.
- Taskleistenicon unter Windows erfolgreich getestet: Sowohl beim Start über die BAT-Datei als auch bei der neu erstellten EXE wird nun das festgelegte Programmsymbol angezeigt. Die vorherige Lösung mit Tkinter-Icon und Anwendungskennung allein hatte das Problem noch nicht behoben.
- Die Position von Windows-Systemdialogen wird teilweise vom Betriebssystem bestimmt und kann nicht in jedem Fall exakt zentriert werden.
- Änderungen betreffen die Oberfläche; die Such- und Erkennungslogik bleibt unverändert.

### Versionierung und Repository
- Versionsangaben von TB2-Textfinder und TB2-Negativtester auf **1.8.7** gesetzt.
- GitHub-Schaltfläche über Pull Request #8 von `dev` nach `main` übernommen. Die weiteren Oberflächenänderungen befinden sich derzeit im Entwicklungsbranch `dev`.

## [1.8.6] – 2026-11-11

### Neu
- Option **„Nur ganze Wörter“** als zweites Kontrollkästchen ergänzt und standardmäßig aktiviert. Die Ganzwortsuche berücksichtigt Wortgrenzen in Klartext und bekannten TB2-Glyphenprofilen; Bindestriche gelten als Wortgrenzen.
- Laufende Suche über **„Suche abbrechen“** abbrechbar.
- Dauerhafte Zusammenfassung der letzten Suche getrennt von der laufenden Statusanzeige.

### Verbesserungen
- Zweistufige Ganzwortsuche: Zuerst schnelle Kandidatenprüfung, dann Wortgrenzenprüfung nur bei möglichen Treffern.
- Während einer Suche ist **„Leeren“** deaktiviert.
- Versionsnummern von Textfinder und Negativtester auf **1.8.6** vereinheitlicht.

### Tests und Repository-Pflege
- Regressionstests für Ganzwortsuche in Klartext und bekannten Glyphenprofilen ergänzt.
- Manuelle Prüfung der Ganzwortsuche mit „Hagen“ und „Meyer“ auf 7.879 Dateien: kontrollierte Treffer korrekt; für „Hagen“ ca. 86 s mit Ganzwortsuche gegenüber ca. 88 s ohne Ganzwortfilter.
- Vier Benchmark-Skripte in `tests/` verschoben; Import- und Aufrufpfade angepasst.
- Vier interaktive Windows-Batchdateien zum Starten der Benchmarks mit Parameterabfrage ergänzt und ebenfalls in `tests/` abgelegt. Batchdateien unter Windows erfolgreich erprobt.

### Hinweise
- Die Ganzwortsuche basiert auf empirisch bekannten Dateimustern und kann bei unbekannten Varianten Treffer übersehen.
- Die Aufräumarbeiten an den Benchmarks sind Bestandteil des Entwicklungsstands **1.8.6**; keine zusätzliche Versionsnummer.

## [1.8.5] – 2026-11-11

### Verbesserungen
- Ressourcenpfad-Maskierung beschleunigt: Der Regex für historische Netzwerkpfade wird nur ausgeführt, wenn der Anker `\\SYS\\` in den Dateidaten vorkommt.
- Benchmark-Skript `benchmark_resource_paths.py` zum Vergleich der Pfadmaskierung ergänzt.

### Praxistests
- Suche nach „Hagen“ über 7.879 Dateien: 286 s → 87 s bei 21 identischen Treffern.
- Suche über 14.539 Dateien: 506 s → 233 s bei 111 identischen Treffern und Dateipfaden.
- Die Ergebnisse belegen die Übereinstimmung der getesteten Bestände, nicht sämtlicher denkbarer Dateivarianten.

## [1.8.4] – 2026-11-10 (Releasevorbereitung)

### Neu
- Zwei Suchmodi: **Schnell** (Standard; erkannte JPEG-Datenbereiche werden übersprungen) und **Vollständig** (Suche über alle Bytes).
- Laufzeit der Suche wird in der Statusanzeige ausgegeben.
- **Info**-Fenster mit Programmname, Versionsnummer, bisherigen Hinweisen und separater Anzeige der vollständigen MIT-Lizenz.
- Erkennung und Maskierung eingebetteter Ressourcen- und Netzwerkdateipfade, unter anderem mit den Endungen `.STN`, `.ORN` und `.BAU`, zur Verringerung von Fehlalarmen.

### Verbesserungen
- Schnellmodus steht in der Oberfläche an erster Stelle und ist vorausgewählt.
- Der bisherige Hinweistext wurde aus dem Hauptfenster in das Info-Fenster verlagert.
- MIT-Copyright-Hinweis auf `Roga Hagen (roga@hagen.me)` aktualisiert.
- Suche nach `.TB2`- und `.TBL`-Dateien; Ergebnisliste weiterhin mit vollständigen Dateipfaden.

### Praxiserfahrung und Einschränkungen
- Bei einer manuell kontrollierten Suche nach „Hagen“ wurden durch die Pfadfilterung zahlreiche Treffer aus gespeicherten Dateipfaden ausgeschlossen.
- Die zusätzliche Pfadanalyse kann die Suche verlangsamen.
- **Schnell** kann Treffer übersehen; bei Zweifeln **Vollständig** verwenden.
- Die Formaterkennung bleibt empirisch und kann bei unbekannten Dateivarianten Treffer übersehen. Die Originaldateien werden nicht verändert.

## [1.8.0] – 2026-11-07 (Releasepaket vorbereitet)

**Enthalten:** TB2-Textfinder 1.7 und TB2-Negativtester 1.2.

### Neu
- Negativtester: Treffer nach möglichen Textfragmenten, vermutlich textfreien Dateien und Fehlern/leeren Dateien filtern – ohne erneuten Scan.
- TXT-Export und Kopieren berücksichtigen die aktuell gefilterte Liste.
- Dreistufige Erkennung: vollständiges bekanntes Muster (mindestens drei Zeichen), Fragment (zwei Zeichen), kein bekanntes Muster/Fragment.
- Erweiterte empirische Textprofile mit 80, 98, 106 und 587 Bytes Zeichenabstand und variablen Steuerbytes.
- Zusätzliche Referenzfälle mit Namen, Datumsangaben und Umlauten.

### Praxistest
- Bei 14.538 Dateien wurden 14 zur weiteren Untersuchung angezeigt. Das ist keine garantierte Texterkennungsquote: Es gibt reine Grafikdateien und potenziell unbekannte Textstrukturen.

### Einschränkungen
- „Enthält vermutlich keinen Text“ ist keine Gewissheit.
- Fragmente können auch in Grafikdaten vorkommen.
- Windows benötigt Python 3.10+ inklusive Tkinter; keine eigenständige EXE.
- GUI nicht automatisiert unter Windows getestet.

## [0.7.0] – früherer GitHub-Stand
- Experimenteller TB2-Finder für Signum-/SignumNext-Dateien, mit Windows-Oberfläche und Ordnersuche.
- Erste Glyphenprofile und Negativtester.
