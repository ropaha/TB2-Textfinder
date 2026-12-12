# TB2-Textfinder

A small Windows utility for searching text in `.TB2` files from different Signum / SignumNext file-format generations.

**Current development version:** 2.3.2-dev (latest release: 2.3.1)

![TB2-Textfinder project banner](images/banner.svg)

## Development and AI Assistance

This project was created through close collaboration between a human and artificial intelligence.

- **Roga (ropaha)** – project initiator, domain requirements, reverse engineering, practical testing, quality assurance and release management.
- **ChatGPT (OpenAI), called Cortana** – software architecture, implementation, refactoring, troubleshooting, automated tests and documentation.
- **Claude (Anthropic)** – additional independent code reviews, quality analysis and suggestions for improvement.

The use of artificial intelligence is a deliberate and transparent part of this project. Decisions about changes and releases, as well as final verification, remain the responsibility of the project maintainer.

## Features

- Search a selected folder for `.TB2` and `.TBL` files, optionally including subfolders.
- Search plain text and several empirically observed glyph/record patterns; optional whole-word search with optimized boundary checks.
- Skip recognized JPEG regions and mask recognizable embedded resource and network paths to reduce false positives.
- Case-insensitive search by default, including German umlauts.
- Display full paths for matching files.
- Copy or save matching paths as a text file.
- Open a selected result with the Windows application associated with `.TB2` files, by double-clicking or using the **Datei öffnen** button.
- TB2 files are read-only; the tool does not modify them.

## Additional tools and settings

- Text counter: count characters (excluding spaces) and lines by font.

- Signum Analyzer: review file versions, character and line counts, and unresolved cases; persist manually confirmed review decisions. Start with `Start_TB2_Analyzer.bat`.

### Internal developer tools

- Negative tester: review suspicious files, filter results and export TXT/diagnostic ZIP reports; start with `tools/Start_Negativtester.bat`.
- Regression tester: create and compare JSON references, including glyph sequence hashes; start with `tools/Start_Regressiontester.bat`.
- Shared settings and the central SHA-256-based ignore list are stored in `%LOCALAPPDATA%\Signum Textfinder`. Existing `ignore.txt` files are imported once without modification. Changed files become eligible for review again.

## Resource catalog

In **Settings → Directories**, select the Signum root folder. It must contain the subfolders `TBL`, `FNT`, `STN`, `ORN` and `BAU`. The Signum TBL folder may also be a subfolder within `TBL`.

The shared local catalog `resources.json` in `%LOCALAPPDATA%\Signum Textfinder` records FNT, FN2, FN3, STN, ORN and BAU files with relative paths, file sizes, modification times and SHA-256 checksums.

- At startup, new, modified and removed resources are detected automatically. Unchanged files are identified by path, size and modification time and are not hashed again.
- A missing or incompatible catalog is rebuilt when a valid root folder is configured, even if automatic checking is disabled.
- Automatic checking can be disabled under **Settings → Resource catalog**. All three end-user applications then display a persistent notice. Resource changes may remain undetected until the next refresh.
- **Rebuild resource catalog** recalculates all checksums regardless of the automatic check setting. Changes to the root folder must be saved first.
- Automatic checks lasting longer than 1.5 seconds display a progress window. Read errors leave the previous catalog intact.

Catalog creation does not modify the resource files themselves. Internal developer tools retain their own resource dialog for diagnostic purposes.

## Text counter: identical fonts

The text counter automatically groups unambiguously resolved Signum fonts with identical SHA-256 checksums, even if their file names or directories differ. This requires a valid resource catalog for the configured Signum root folder.

- The preferred group name comes from the shallowest directory; ties are resolved by comparing path components alphabetically.
- Groups display the font name without its path when the name is unique. Paths remain visible when names conflict.
- Expanding a group reveals the original counted font names and relative paths with their character counts. **Expand all / Collapse all** toggles the groups.
- Sorting also applies within each group. The total character count remains unchanged.
- Ambiguous or unresolved fonts remain separate; no grouping takes place without a matching catalog. Partial counts remain visible after cancellation.

## Languages and translations

The user interface is available in German, English, Danish, French, Italian, Dutch and Polish. The language can be changed in the shared settings dialog without restarting the application.

**Note:** Translations from German were generated with the help of artificial intelligence (AI) and may contain linguistic or technical errors. Corrections are welcome and can be submitted via [GitHub Issues](https://github.com/ropaha/TB2-Textfinder/issues).

## Interface preview

![Illustrative interface preview](images/screenshot.svg)

*Illustrative preview, not an actual screenshot of a running application. The real appearance may vary by version and Windows theme.*

## Run on Windows

Requirements: Windows and Python 3.10 or newer with Tkinter.

1. Download or clone this repository.
2. Double-click `Start_TB2_Textfinder.bat`.
3. Enter a search term, choose a folder, and click **Suchen** (Search).

No third-party packages are required to run the Python script directly. Keep the shared `tb2/` package in the project directory.

## Download or build a standalone Windows executable

### Download a ready-to-use executable from a GitHub release

1. Open the desired version under [Releases](https://github.com/ropaha/TB2-Textfinder/releases).
2. Under **Assets**, download `TB2_Textfinder.exe`, `TB2_Textcounter.exe` or `TB2_Analyzer.exe`.
3. Run the downloaded executable on Windows. Python is not required.

#### Verify executable integrity (SHA-256)

GitHub provides a SHA-256 checksum under **Assets** for each published executable. You can use it to verify that the downloaded file matches the published file.

**PowerShell:**

```powershell
Get-FileHash "C:\Path\TB2_Textfinder.exe" -Algorithm SHA256
```

**Alternatively, using Windows Command Prompt (CMD):**

```cmd
certutil -hashfile "C:\Path\TB2_Textfinder.exe" SHA256
```

Compare the resulting 64-character hexadecimal value with the SHA-256 checksum shown on GitHub (without the `sha256:` prefix). Letter case does not matter.

**Automatic comparison using PowerShell:**

```powershell
(Get-FileHash "C:\Path\TB2_Textfinder.exe" -Algorithm SHA256).Hash -eq "EXPECTED-HASH"
```

- `True`: The checksums match.
- `False`: The checksums do not match. Do not run the file.

**Note:** A matching checksum confirms integrity against the published file but does not replace a digital signature.

### Build an executable locally from source

1. Install Python 3.10 or newer.
2. Open the `packaging` subfolder in the project directory and double-click `Build_EXE.bat`. This builds all three end-user applications.
3. On the first run, an internet connection is needed to install PyInstaller.
4. The three executables are created in `dist`: `TB2_Textfinder.exe`, `TB2_Textcounter.exe` and `TB2_Analyzer.exe`.

The build script creates a local virtual environment in `.venv`, installs PyInstaller there, and builds a single-file, windowed executable. The Python runtime is bundled, so Python does not need to be installed on the target computer.

The manual GitHub Actions test build uploads all three executables in one artifact; official releases publish all three as individual assets. Starting with 2.0.0, both the negative tester and regression tester are internal Python tools. Previous releases remain unchanged. Old executables in `dist` are not automatically deleted.

## Known format observations

The following patterns have been observed in the sample files examined so far:

- 106-byte record spacing (`0x6A`) with marker `81 00 00`.
- Another observed marker using the 106-byte spacing.
- Older 80-byte spacing (`0x50`) with marker `81 00 00`.
- Early 80-byte spacing (`0x50`) with marker `81 7C E9 E4 58 09`.
- Single-byte character encodings such as CP850, CP437, CP1252 and Latin-1 are considered for glyph profiles.

These observations are **not a complete or official specification** of the TB2 file format. They are empirical findings based on a limited set of sample files. A search miss does not prove that the text is absent from a file.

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
