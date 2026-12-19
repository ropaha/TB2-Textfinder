# Signum Textfinder

Search reads stored text lines directly from the document structure. Resource paths and embedded images are not searched as text. Documents that cannot be read completely are reported separately.

A local application for searching text in TB2/TBL files. Launch using `Start_Signum-Textfinder.bat` or `Signum-Textfinder.exe`.

![Application interface](../images/screenshots/signum-textfinder-en.png)

## Usage

1. Select a search folder within the Signum TBL folder.
2. Enter a search term and include subfolders if needed.
3. Set the search options and click **Search**.
4. Select results, open files, or copy or save the result paths as a TXT file.

Search uses the original stored characters, even if a font cannot render them. Textcounter and Analyzer may exclude such characters from counts for certain historical file versions. See [File formats and versions](signum-formats-en.md).

## Search options

By default, searches are case-insensitive, including German umlauts. Whole-word search respects word boundaries.

## File preview

Use **Preview** to view files without launching Signum. The separate window follows the selection in the results list.

### Text lines

The text tab displays the recognized text lines and their fonts.

![File preview – recognized text](../images/screenshots/signum-textfinder-preview-text-en.png)

### Design

The **Design** tab displays an existing JPG file with the same base name; missing or potentially outdated designs are flagged.

![File preview – design](../images/screenshots/signum-textfinder-preview-image-en.png)

**Open file** uses the Windows file association.

## Settings

The Signum root folder and folder history are shared across applications. See [Initial setup and directories](../README_EN.md#initial-setup-and-directories).

## Limitations and privacy

Searches run locally and do not modify original files. Recognition is based on empirically examined file formats. A missing match does not prove that the text is absent; the preview may also be incomplete.

For problems, see [Report a bug](../README_EN.md#report-a-bug).

For more information about the shared dialog, see [Settings](signum-settings-en.md).

For more information, see [File formats and versions](signum-formats-en.md).
