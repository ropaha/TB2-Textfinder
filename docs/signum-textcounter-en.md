# Signum Textcounter

Counting uses stored text lines from the document structure. Spaces are excluded. Documents that cannot be read completely do not contribute partial counts.

A local application for counting characters and lines by font in TB2/TBL files. Launch using `Signum_Textcounter.py` or `Signum-Textcounter.exe`.

![Application interface](../images/screenshots/signum-textcounter-en.png)

## Usage

1. Select a folder within the Signum TBL folder.
2. Start counting.
3. Review character and line totals and the breakdown by font.

Spaces are excluded from character counts. If counting is cancelled, the results collected so far remain visible.

## Identical fonts

When a valid resource catalog is available, unambiguously identified fonts with identical SHA-256 checksums are grouped together, even if their filenames or directories differ.

- The preferred group name comes from the shallowest directory; ties are resolved by comparing path components alphabetically.
- Paths remain visible when names conflict.
- Expanding a group shows original names, relative paths and character counts. **Expand all / Collapse all** switches between views.
- Sorting also applies within groups. The total character count remains unchanged.
- Fonts that cannot be identified unambiguously remain separate. No grouping occurs without a suitable catalog.

## Settings and resource catalog

Set the Signum root folder under **Settings → Directories**. Under **Settings → Resource catalog**, configure automatic updates or rebuild the catalog. If automatic updates are disabled, resource changes may go unnoticed.

For more information, see [Resource catalog](../README_EN.md#resource-catalog).

## Glyph validation

For ABCD0350 and ABCD0725, characters confirmed to be non-renderable are excluded from counts when a suitable resource catalog is available. Unresolved characters are retained. Validation is independent of the Analyzer's optional resource checks. Without a suitable catalog, structure-based counting continues. See [File formats and versions](signum-formats-en.md).

## Limitations and privacy

Processing runs locally and does not modify original files.

For problems, see [Report a bug](../README_EN.md#report-a-bug).

For more information about the shared dialog, see [Settings](signum-settings-en.md).

For more information, see [File formats and versions](signum-formats-en.md).
