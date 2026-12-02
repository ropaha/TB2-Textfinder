# Signum Analyzer

Lokales Anwenderprogramm zur Qualitätskontrolle von TB2-/TBL-Beständen. Start über `Start_TB2_Analyzer.bat` oder `TB2_Analyzer.exe`.

## Bedienung

1. Ordner auswählen und Analyse starten.
2. Statistik nach Dateiversion prüfen.
3. **Zu prüfende Dateien** öffnen und auffällige Dateien in Signum kontrollieren.
4. Bestätigte textlose Dateien ignorieren; bei Bedarf Ignorieren aufheben.

Ignorierte Prüffälle werden standardmäßig aus den Warnungs- und Prüfzahlen herausgerechnet. Die Checkbox blendet sie wieder ein. Datei-, Zeichen- und Zeilensummen bleiben unverändert. Prüfentscheidungen werden lokal gespeichert; geänderte Dateien können erneut zur Prüfung erscheinen.

## Grenzen und Datenschutz

Keine Netzwerkübertragung, keine Änderungen an Originaldateien. Kein Diagnose-ZIP. Die Erkennung beruht auf empirisch untersuchten Formaten; null offene Prüffälle garantieren keine vollständige Texterkennung in anderen Beständen oder bereits teilweise erkannten Dateien.
