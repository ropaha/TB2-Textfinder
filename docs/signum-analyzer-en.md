# Signum Analyzer

Fully read documents without text lines are counted separately and are not review items for that reason alone. Incomplete structures and parser diagnostics are reported as warnings.

A local application for quality checks of TB2/TBL collections. Launch using `Start_Signum-Analyzer.bat` or `Signum-Analyzer.exe`.

![Application interface](../images/screenshots/signum-analyzer-en.png)

## Usage

1. Select a folder and start the analysis.
2. Review the statistics by file version.
3. Open **Files to review** and inspect flagged files in Signum.
4. Ignore files confirmed to contain no text; undo the ignore decision if needed.

Ignored review items are excluded from warning and review counts by default. The checkbox includes them again. File, character and line totals remain unchanged. Review decisions are stored locally; modified files may reappear for review.

## Resource checks

Set the Signum root folder under **Settings → Directories**. The **Check resources** option on the Analyzer tab enables checks of resource references during analysis. The **Resources** button then displays the results.

Automatic updates of the shared resource catalog at program startup are independent of these checks. Configure them under **Settings → Resource catalog**, where the catalog can also be rebuilt completely. If automatic updates are disabled, resource changes may go unnoticed until the next rebuild; the main window displays a corresponding notice.

For more information, see [Resource catalog](../README_EN.md#resource-catalog).

## Glyph validation

For ABCD0350 and ABCD0725, characters confirmed to be non-renderable are excluded from counts when a suitable resource catalog is available. Unresolved characters are retained. Validation is independent of the Analyzer's optional resource checks. Without a suitable catalog, structure-based counting continues. See [File formats and versions](signum-formats-en.md).

## Limitations and privacy

No network transmission, no modifications to original files and no diagnostic ZIP. Recognition is based on empirically examined formats; zero outstanding review items do not guarantee complete text recognition in other collections or files that have already been partially recognized.

For more information about the shared dialog, see [Settings](signum-settings-en.md).

For more information, see [File formats and versions](signum-formats-en.md).
