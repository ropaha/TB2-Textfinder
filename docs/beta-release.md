# Beta-Releases für externe Tests

Der Workflow **Windows Beta Release** dient der Überprüfung von Fehlerkorrekturen durch externe Anwender. Er ist kein offizieller Release.

## Ablauf

1. Fehler in einem von dev abgeleiteten Fix-Branch korrigieren. CI prüfen.
2. Unter Actions → Windows Beta Release → Run workflow den Workflow aus main starten und unter source_branch den zu testenden Branch angeben (z. B. fix/parser).
3. Der Workflow prüft Übersetzungen, Ruff und pytest, vergibt im temporären Checkout eine Version wie 2.3.2-beta.123456.1 (Run-ID und Versuch) und baut die drei EXE-Dateien.
4. Der separate Publish-Job veröffentlicht einen Pre-Release mit Tag, Quellbranch und vollständiger Commit-ID. Der Tag verweist auf den unveränderten Quellcommit; die Beta-Version wird ausschließlich während des Builds gesetzt.
5. Link zum Pre-Release an den Tester weitergeben. Bei weiteren Korrekturen einen neuen Lauf starten.
6. Erst nach erfolgreicher Rückmeldung den Fix nach dev übernehmen. Nicht mehr benötigte Beta-Releases und zugehörige Tags können anschließend manuell gelöscht werden.

Der Quellbranch muss auf einem Entwicklungsstand mit der Beta-Unterstützung basieren und eine APP_VERSION mit -dev enthalten. Zulässig sind dev sowie fix/, feature/, refactor/ und test/. Der Workflow ändert weder main noch dev und überschreibt keine Releases. Beta-Releases sind öffentlich; vertrauliche Originaldateien bleiben ausschließlich im privaten Supportkanal. Regressionstests verwenden anonymisierte oder synthetische Daten.

## Erster Praxistest

Der manuelle Workflow ist erst nach Übernahme in main regulär verfügbar. Dann einen Testlauf mit dev starten und prüfen:

- Alle Prüfungen und beide Jobs erfolgreich.
- Genau drei lauffähige EXEs, Beta-Version und korrekter Quellbranch im Info-Fenster.
- Commit-ID entspricht dem ausgewählten Quellcommit; Tag verweist auf diesen Commit.
- Release als Pre-Release gekennzeichnet, offizieller Latest Release unverändert.
- Keine Änderungen an main oder dev; Test-Release und Tag anschließend entfernen.

Bei einem fehlgeschlagenen Publish-Job prüfen, ob bereits ein Release oder Tag entstanden ist, bevor ein neuer Lauf gestartet wird. Bestehende Releases werden nicht überschrieben.
