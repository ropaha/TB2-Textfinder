# TB2-Textfinder

A small Windows utility for searching text in `.TB2` files from different Signum / SignumNext file-format generations.

**Current development version:** 2.5.1-dev (latest release: 2.5.0)

![TB2-Textfinder project banner](images/banner.svg)

## Development and AI Assistance

This project was created through close collaboration between a human and artificial intelligence.

- **Roga (ropaha)** – project initiator, domain requirements, reverse engineering, practical testing, quality assurance and release management.
- **ChatGPT (OpenAI), called Cortana** – software architecture, implementation, refactoring, troubleshooting, automated tests and documentation.
- **Claude (Anthropic)** – additional independent code reviews, quality analysis and suggestions for improvement.

The use of artificial intelligence is a deliberate and transparent part of this project. Decisions about changes and releases, as well as final verification, remain the responsibility of the project maintainer.

## User guides

Offline help is available via **Help** or F1. When running from Python source, help additionally requires `python -m pip install Markdown`.

[Textfinder](docs/signum-textfinder-en.md) · [Text counter](docs/signum-textcounter-en.md) · [Analyzer](docs/signum-analyzer-en.md) · [Settings](docs/signum-settings-en.md) · [File formats and versions](docs/signum-formats-en.md)

## Features

- Search a selected folder for `.TB2` and `.TBL` files, optionally including subfolders.
- Search stored text lines using a version-specific structure-based parser; optional whole-word search.
- Image data and resource paths are not searched as text.
- Report unknown file versions and headers with an exportable list of paths.
- Case-insensitive search by default, including German umlauts.
- Display full paths for matching files.
- Copy or save matching paths as a text file.
- Open a selected result with the Windows application associated with `.TB2` files, by double-clicking or using the **Datei öffnen** button.
- TB2 files are read-only; the tool does not modify them.

## Textfinder and Negativtester: file preview

After searching or scanning, select one result and click **Vorschau** (Preview). A separate non-modal window displays the file path and recognized text lines with their respective fonts in a table, without launching Signum.

- The preview automatically follows the selection in the results list. Arrange the main and preview windows side by side or vertically and use the arrow keys to browse results.
- Column widths adapt to the contents and can be adjusted manually. Long lines can be scrolled horizontally.
- **Datei öffnen** (Open file) opens the displayed design using the Windows file association.
- The **Design** tab displays a matching JPG in the same folder, scaled proportionally to fit the window. If no text line contains at least three non-space characters, an available design is preferred; short fragments remain visible in the text tab. Missing, unreadable or potentially outdated JPGs are indicated.
- The preview reads the file in the background using the shared structure-based parser. It does not modify files. Unknown formats and special characters may result in incomplete or differing text.

## Additional tools and settings


Under **Settings → General**, **Remember last window size** can be disabled (enabled by default). Window sizes are stored individually, not window positions. When disabled, windows open at their minimum size. Previously saved sizes are retained and restored when windows are reopened after re-enabling the option.

- Text counter: count characters (excluding spaces) and lines by font.

- Signum Analyzer: review file versions, character and line counts, and unresolved cases; persist manually confirmed review decisions. Start with `Start_Signum-Analyzer.bat`.

### Internal developer tools

- Negative tester: review suspicious files, filter results and export TXT/diagnostic ZIP reports; start with `tools/Start_Signum-Negativtester.bat`.
- Regression tester: create and compare JSON references, including glyph sequence hashes; start with `tools/Start_Signum-Regressiontester.bat`.
- Shared settings (`settings.json`) and the central SHA-256-based ignore list are stored in `%LOCALAPPDATA%\Signum Textfinder`. An existing `TB2-Textfinder.json` is automatically migrated if `settings.json` does not exist; the old file remains unchanged. Existing `ignore.txt` files are imported once without modification. Changed files become eligible for review again.

## Initial setup and directories

On startup without a valid Signum root folder, a welcome dialog guides the user to the folder picker. The root must contain the `TBL`, `FNT`, `STN`, `ORN` and `BAU` subfolders. Cancelling exits the application. Existing valid settings are migrated.

- Change the shared root folder under **Settings → Directories**. The TBL folder is derived automatically.
- The folder selector in all five applications lists the TBL folder and up to ten recently used subfolders. History and the last selection are stored per root and shared across applications.
- Only the active TBL folder and its subfolders can be selected for searching or scanning. Changing the root rebuilds the resource catalog before saving the settings.

## Resource catalog

The shared local catalog `resources.json` in `%LOCALAPPDATA%\Signum Textfinder` records FNT, FN2, FN3, STN, ORN and BAU files with relative paths, file sizes, modification times and SHA-256 checksums.

- At startup, new, modified and removed resources are detected automatically. Unchanged files are identified by path, size and modification time and are not hashed again.
- A missing, incompatible or differently rooted catalog is rebuilt when a valid root folder is configured, even if automatic checking is disabled.
- Automatic checking can be disabled under **Settings → Resource catalog**. All three end-user applications then display a persistent notice. Resource changes may remain undetected until the next refresh.
- **Rebuild resource catalog** recalculates all checksums regardless of the automatic check setting. Changes to the root folder must be saved first.
- Automatic checks lasting longer than 1.5 seconds display a progress window. Read errors leave the previous catalog intact.

The catalog also includes recognized Signum font character tables (schema 4).

Catalog creation does not modify the resource files themselves. Internal developer tools retain their own resource dialog for diagnostic purposes.

## Font-based glyph validation

For historical file versions `ABCD0350` and `ABCD0725`, glyph validation checks stored characters against the character tables of unambiguously resolved Signum fonts in the matching resource catalog. Known character substitutions are taken into account. Characters confirmed to be non-renderable are excluded from counts; unresolved characters are retained and may trigger warnings. Without a suitable catalog, structure-based counting remains unchanged. Text searches continue to use the original stored characters. Files are not modified.

## Text counter: identical fonts

The text counter automatically groups unambiguously resolved Signum fonts with identical SHA-256 checksums, even if their file names or directories differ. This requires a valid resource catalog for the configured Signum root folder.

- The preferred group name comes from the shallowest directory; ties are resolved by comparing path components alphabetically.
- Groups display the font name without its path when the name is unique. Paths remain visible when names conflict.
- Expanding a group reveals the original counted font names and relative paths with their character counts. **Expand all / Collapse all** toggles the groups.
- Sorting also applies within each group. The total character count remains unchanged.
- Ambiguous or unresolved fonts remain separate; no grouping takes place without a matching catalog. Partial counts remain visible after cancellation.

## Languages and translations

The user interface is available in German and English. The language can be changed in the shared settings dialog without restarting the application.

**Note:** Translations from German were generated with the help of artificial intelligence (AI) and may contain linguistic or technical errors. Corrections are welcome and can be submitted via [GitHub Issues](https://github.com/ropaha/TB2-Textfinder/issues).

## Interface preview

![Signum Textfinder application interface](images/screenshots/signum-textfinder-en.png)

## Run on Windows

Requirements: Windows and Python 3.10 or newer with Tkinter.

1. Download or clone this repository.
2. Double-click `Start_Signum-Textfinder.bat`.
3. Enter a search term, choose a folder, and click **Suchen** (Search).

No third-party packages are required to run the Python script directly. Keep the shared `tb2/` package in the project directory.

## Download or build a standalone Windows executable

### Download a ready-to-use executable from a GitHub release

1. Open the desired version under [Releases](https://github.com/ropaha/TB2-Textfinder/releases).
2. Under **Assets**, download `Signum-Textfinder.exe`, `Signum-Textcounter.exe` or `Signum-Analyzer.exe`.
3. Run the downloaded executable on Windows. Python is not required.

#### Verify executable integrity (SHA-256)

GitHub provides a SHA-256 checksum under **Assets** for each published executable. You can use it to verify that the downloaded file matches the published file.

**PowerShell:**

```powershell
Get-FileHash "C:\Path\Signum-Textfinder.exe" -Algorithm SHA256
```

**Alternatively, using Windows Command Prompt (CMD):**

```cmd
certutil -hashfile "C:\Path\Signum-Textfinder.exe" SHA256
```

Compare the resulting 64-character hexadecimal value with the SHA-256 checksum shown on GitHub (without the `sha256:` prefix). Letter case does not matter.

**Automatic comparison using PowerShell:**

```powershell
(Get-FileHash "C:\Path\Signum-Textfinder.exe" -Algorithm SHA256).Hash -eq "EXPECTED-HASH"
```

- `True`: The checksums match.
- `False`: The checksums do not match. Do not run the file.

**Note:** A matching checksum confirms integrity against the published file but does not replace a digital signature.

### Build an executable locally from source

1. Install Python 3.10 or newer.
2. Open the `packaging` subfolder in the project directory and double-click `Build_EXE.bat`. This builds all three end-user applications.
3. On the first run, an internet connection is needed to install PyInstaller.
4. The three executables are created in `dist`: `Signum-Textfinder.exe`, `Signum-Textcounter.exe` and `Signum-Analyzer.exe`.

The build script creates a local virtual environment in `.venv`, installs PyInstaller there, and builds a single-file, windowed executable. The Python runtime is bundled, so Python does not need to be installed on the target computer.

The manual GitHub Actions test build uploads all three executables in one artifact; official releases publish all three as individual assets. Starting with 2.0.0, both the negative tester and regression tester are internal Python tools. Previous releases remain unchanged. Old executables in `dist` are not automatically deleted.

## Supported file formats

See [File formats and versions](docs/signum-formats-en.md) for supported identifiers, recognition limits and exporting unknown versions. Historical pattern analyses remain in the research area.

## Tests

The parser tests use synthetic byte sequences and do not require customer data:

```powershell
py -3 -m pip install -r requirements-dev.txt
py -3 -m pytest -q
```

## Report a bug

Report application or recognition errors using the [GitHub issue form](https://github.com/ropaha/TB2-Textfinder/issues/new?template=bug_report.yml). If you do not have a GitHub account, email [textfinder@hagen.me](mailto:textfinder@hagen.me).

Include the application name, version (About dialog), description, expected and actual result, and Windows and Signum versions if known.

For recognition errors, also provide:

- The affected TB2/TBL file.
- Its corresponding LST file: open the design in Signum and export the text list from the text dialog as an LST file.
- Relevant font files if requested.

**Privacy:** Do not attach these files to a public GitHub issue. Send them privately by email, including the issue number if applicable. Check that you are permitted to share the files before sending them.

## Privacy

Searches run locally on your computer. The program does not upload TB2 files and does not modify them. Before sharing sample files, make sure they contain no customer or other confidential information.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).

## Disclaimer

This is an independent community project for investigating TB2 files. It is not affiliated with, endorsed by, or an official product of the Signum / SignumNext vendor.

## Central build system

`packaging/build.py` defines the shared PyInstaller configuration for local builds and both GitHub workflows. `packaging/Build_EXE.bat` is the single batch build launcher. Alternatively use `python packaging/build.py all --local`; individual targets are `textfinder`, `textcounter` and `analyzer`. Use `--dry-run` to preview commands without building.

