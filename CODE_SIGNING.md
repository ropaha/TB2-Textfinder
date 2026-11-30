# Code signing policy (proposed)

Status: preparation for an application to SignPath Foundation. Releases are currently unsigned. This policy does not imply acceptance or an existing signing service.

## Scope and responsibilities

The project is Signum Textfinder (TB2-Textfinder), an MIT-licensed Windows utility for searching and counting text in Signum files.

- Author, reviewer and release/signing approver: [ropaha](https://github.com/ropaha), repository owner and maintainer.
- External contributions must be reviewed by the maintainer before merging.
- All team members must use multi-factor authentication on GitHub and SignPath.

## Proposed signing process

Only official release builds of TB2_Textfinder.exe and TB2_Textcounter.exe from the public repository's main branch are eligible. Builds must originate from the automated GitHub Actions workflow and use the repository's build scripts. The maintainer reviews source, build configuration and release version, and manually approves each signing request. Signed artifacts must be verified before publication. Local builds and development/test builds are outside this policy. No signing credentials will be committed to the repository.

Both executables use ProductName "Signum Textfinder" and the same ProductVersion per release. The project will comply with SignPath's artifact restrictions and cooperate with investigations of reported policy violations.

## Privacy

The public applications process selected files locally and do not upload them or transmit telemetry. Users may explicitly select network folders or open files using an associated external application. Such applications are outside this project's control. Settings and the ignore list are stored locally. Users can choose where to save exported results.

## Signing provider

If the application is accepted, the required provider attribution will be added here and on the project home and release pages before signed releases are published.
