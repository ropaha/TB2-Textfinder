# Signum Analyzer

Vollständig gelesene Dokumente ohne Schriftzeilen werden separat gezählt und sind allein deshalb keine Prüffälle. Unvollständige Strukturen und Parserdiagnosen werden als Warnungen ausgewiesen.

Lokales Anwenderprogramm zur Qualitätskontrolle von TB2-/TBL-Beständen. Start über `Start_Signum-Analyzer.bat` oder `Signum-Analyzer.exe`.

![Programmoberfläche](../images/screenshots/signum-analyzer-de.png)

## Bedienung

1. Ordner auswählen und Analyse starten.
2. Statistik nach Dateiversion prüfen.
3. **Zu prüfende Dateien** öffnen und auffällige Dateien in Signum kontrollieren.
4. Bestätigte textlose Dateien ignorieren; bei Bedarf Ignorieren aufheben.

Ignorierte Prüffälle werden standardmäßig aus den Warnungs- und Prüfzahlen herausgerechnet. Die Checkbox blendet sie wieder ein. Datei-, Zeichen- und Zeilensummen bleiben unverändert. Prüfentscheidungen werden lokal gespeichert; geänderte Dateien können erneut zur Prüfung erscheinen.

## Ressourcenprüfung

Unter **Einstellungen → Verzeichnisse** den Signum-Stammordner hinterlegen. Die Option **Ressourcen überprüfen** im Bereich Analyzer aktiviert die Prüfung der Ressourcenreferenzen während der Analyse. Die Schaltfläche **Ressourcen** zeigt anschließend die Prüfergebnisse.

Die automatische Aktualisierung des gemeinsamen Ressourcenkatalogs beim Programmstart ist davon unabhängig. Sie kann unter **Einstellungen → Ressourcenkatalog** konfiguriert werden. Dort lässt sich der Katalog auch vollständig neu erstellen. Bei deaktivierter automatischer Aktualisierung können Ressourcenänderungen bis zum nächsten Neuaufbau unberücksichtigt bleiben; das Hauptfenster zeigt einen entsprechenden Hinweis.

Weitere Informationen: [Ressourcenkatalog](../README.md#ressourcenkatalog).

## Glyphenvalidierung

Bei ABCD0350 und ABCD0725 werden mit einem passenden Ressourcenkatalog nachweislich nicht darstellbare Zeichen von der Zählung ausgeschlossen. Ungeklärte Zeichen bleiben erhalten. Die Validierung ist unabhängig von der optionalen Ressourcenprüfung des Analyzers. Ohne geeigneten Katalog wird weiterhin strukturbasiert gezählt. Siehe [Dateiformate und Dateiversionen](signum-formats-de.md).

## Grenzen und Datenschutz

Keine Netzwerkübertragung, keine Änderungen an Originaldateien. Kein Diagnose-ZIP. Die Erkennung beruht auf empirisch untersuchten Formaten; null offene Prüffälle garantieren keine vollständige Texterkennung in anderen Beständen oder bereits teilweise erkannten Dateien.

Weitere Informationen zum gemeinsamen Dialog: [Einstellungen](signum-settings-de.md).

Weitere Informationen: [Dateiformate und Dateiversionen](signum-formats-de.md).
