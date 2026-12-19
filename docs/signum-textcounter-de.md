# Signum Textcounter

Die Zeichenzählung verwendet die gespeicherten Schriftzeilen der Dateistruktur. Leerzeichen werden nicht gezählt. Unvollständig lesbare Dokumente werden nicht mit Teilzählungen berücksichtigt.

Lokales Anwenderprogramm zur Ermittlung von Zeichen- und Zeilenanzahlen nach Schriftart in TB2-/TBL-Dateien. Start über `Signum_Textcounter.py` oder `Signum-Textcounter.exe`.

![Programmoberfläche](../images/screenshots/signum-textcounter-de.png)

## Bedienung

1. Ordner innerhalb des Signum-TBL-Ordners auswählen.
2. Zählung starten.
3. Zeichen- und Zeilensummen sowie die Aufteilung nach Schriftart prüfen.

Leerzeichen werden bei der Zeichenanzahl nicht mitgezählt. Nach einem Abbruch bleiben die bisherigen Zählergebnisse sichtbar.

## Identische Schriften

Bei gültigem Ressourcenkatalog werden eindeutig zugeordnete Schriften mit identischen SHA-256-Prüfsummen zusammengefasst, auch wenn ihre Dateinamen oder Verzeichnisse abweichen.

- Der bevorzugte Gruppenname stammt aus der geringsten Verzeichnistiefe; bei Gleichstand werden die Pfadbestandteile alphabetisch verglichen.
- Bei Namenskonflikten bleiben die Pfade sichtbar.
- Aufklappen zeigt die Originalnamen, relativen Pfade und Zeichenanzahlen. **Alle aufklappen / Alle zuklappen** wechselt zwischen den Ansichten.
- Die Sortierung gilt auch innerhalb der Gruppen. Die Gesamtzeichenanzahl bleibt unverändert.
- Nicht eindeutig zuordenbare Schriften bleiben einzeln. Ohne passenden Katalog erfolgt keine Zusammenfassung.

## Einstellungen und Ressourcenkatalog

Der Signum-Stammordner wird unter **Einstellungen → Verzeichnisse** festgelegt. Unter **Einstellungen → Ressourcenkatalog** lässt sich die automatische Aktualisierung konfigurieren oder der Katalog neu erstellen. Bei deaktivierter Aktualisierung können Ressourcenänderungen unberücksichtigt bleiben.

Weitere Informationen: [Ressourcenkatalog](../README.md#ressourcenkatalog).

## Glyphenvalidierung

Bei ABCD0350 und ABCD0725 werden mit einem passenden Ressourcenkatalog nachweislich nicht darstellbare Zeichen von der Zählung ausgeschlossen. Ungeklärte Zeichen bleiben erhalten. Die Validierung ist unabhängig von der optionalen Ressourcenprüfung des Analyzers. Ohne geeigneten Katalog wird weiterhin strukturbasiert gezählt. Siehe [Dateiformate und Dateiversionen](signum-formats-de.md).

## Grenzen und Datenschutz

Die Auswertung erfolgt lokal und verändert keine Originaldateien.

Bei Problemen siehe [Fehler melden](../README.md#fehler-melden).

Weitere Informationen zum gemeinsamen Dialog: [Einstellungen](signum-settings-de.md).

Weitere Informationen: [Dateiformate und Dateiversionen](signum-formats-de.md).
