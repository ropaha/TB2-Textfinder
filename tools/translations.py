"""Extract, initialize, update and compile gettext catalogs with Babel."""
import argparse
from pathlib import Path

from babel.messages.catalog import Catalog
from babel.messages.extract import extract_from_file
from babel.messages.mofile import write_mo
from babel.messages.pofile import read_po, write_po

ROOT = Path(__file__).resolve().parent.parent
LOCALES = ROOT / "locales"
KEYWORDS = {"_": None, "tr": None, "N_": None, "ngettext": (1, 2)}


def extract_catalog(root=ROOT):
    catalog = Catalog(project="Signum Textfinder", charset="utf-8")
    paths = sorted([*root.glob("TB2_*.py"), *root.glob("tb2/**/*.py"),
                    *root.glob("tools/**/*.py")])
    for path in paths:
        for line, message, comments, context in extract_from_file(
                "python", str(path), keywords=KEYWORDS, options={"encoding": "utf-8"}):
            catalog.add(message, locations=[(path.relative_to(root).as_posix(), line)],
                        auto_comments=comments, context=context)
    return catalog


def save_po(path, catalog):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as stream:
        write_po(stream, catalog, sort_output=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("extract", "init", "update", "compile"))
    parser.add_argument("language", nargs="?")
    args = parser.parse_args()
    if args.action == "extract":
        save_po(LOCALES / "messages.pot", extract_catalog())
        return
    if not args.language:
        parser.error("A language is required")
    po = LOCALES / args.language / "LC_MESSAGES" / "messages.po"
    if args.action == "init":
        if po.exists():
            parser.error("Catalog already exists; use update")
        catalog = Catalog(locale=args.language, project="Signum Textfinder")
        catalog.update(extract_catalog(), no_fuzzy_matching=True)
        catalog.fuzzy = False
        save_po(po, catalog)
    else:
        with po.open("rb") as stream:
            catalog = read_po(stream, locale=args.language)
        if args.action == "update":
            catalog.update(extract_catalog(), no_fuzzy_matching=True)
            save_po(po, catalog)
        else:
            errors = [(message.id, str(error)) for message, issues in catalog.check()
                      for error in issues]
            if errors:
                parser.error(str(errors))
            with po.with_suffix(".mo").open("wb") as stream:
                write_mo(stream, catalog)


if __name__ == "__main__":
    main()
