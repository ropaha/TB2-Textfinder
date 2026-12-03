# Übersetzungen

Deutsch ist die Quellsprache und der Standard. Babel wird nur zur Entwicklung benötigt.

```bat
python -m pip install -r requirements-dev.txt
python tools/translations.py extract
```

Die Vorlage `locales/messages.pot` enthält die statisch markierten Texte.
Für eine zukünftige englische Übersetzung:

```bat
python tools/translations.py init en
python tools/translations.py update en
python tools/translations.py compile en
```

Nach init die PO-Datei bearbeiten; update übernimmt neue Quelltexte, compile erzeugt
messages.mo. Nicht übersetzte Texte bleiben deutsch. Keine internen Schlüssel,
Dateipfade oder Schriftartnamen übersetzen. Benannte Platzhalter erhalten.
Die EXE-Erstellung bindet vorhandene MO-Dateien automatisch ein.
Eine Sprachauswahl in der GUI ist noch nicht implementiert.

Mit `python tools/translations.py check` wird die Vorlage auf Aktualität geprüft.
Die Vorlage verwendet einen festen technischen Erstellungszeitpunkt für reproduzierbare Ausgabe.
