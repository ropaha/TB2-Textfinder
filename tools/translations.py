"""Extract, initialize, update and compile gettext catalogs with Babel."""
import argparse
from datetime import datetime, timezone
from string import Formatter
from pathlib import Path

from babel.messages.catalog import Catalog
from babel.messages.extract import extract_from_file
from babel.messages.mofile import write_mo
from babel.messages.pofile import read_po, write_po

ROOT = Path(__file__).resolve().parent.parent
LOCALES = ROOT / "locales"
KEYWORDS = {"_": None, "tr": None, "N_": None, "ngettext": (1, 2)}


def extract_catalog(root=ROOT):
    catalog = Catalog(project="Signum Textfinder", charset="utf-8",
                      creation_date=datetime(2000, 1, 1, tzinfo=timezone.utc))
    paths = sorted([*root.glob("Signum_*.py"), *root.glob("tb2/**/*.py"),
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


def catalog_signature(catalog):
    """Compare message IDs, contexts and source locations, not header timestamps."""
    return {(message.id, message.context): frozenset(message.locations)
            for message in catalog if message.id}


def check_template(path, catalog):
    if not path.is_file():
        return False
    with path.open("rb") as stream:
        existing = read_po(stream)
    expected = catalog_signature(catalog)
    actual = catalog_signature(existing)
    for key in sorted(expected.keys() - actual.keys(), key=repr):
        print(f"Missing message: {key!r}")
    for key in sorted(actual.keys() - expected.keys(), key=repr):
        print(f"Obsolete message: {key!r}")
    for key in sorted(expected.keys() & actual.keys(), key=repr):
        if expected[key] != actual[key]:
            print(f"Changed source locations: {key!r}")
    return actual == expected


def named_fields(text):
    return {name for _, name, _, _ in Formatter().parse(text)
            if name and not name.isdigit()}


def placeholder_errors(catalog):
    for message in catalog:
        if not message.id or not message.string or message.fuzzy:
            continue
        sources = (message.id,) if isinstance(message.id, str) else message.id
        targets = (message.string,) if isinstance(message.string, str) else message.string
        for index, target in enumerate(targets):
            if not target:
                continue
            source = sources[min(index, len(sources) - 1)]
            if "python-brace-format" in message.flags:
                try:
                    if named_fields(source) != named_fields(target):
                        yield (message.id, "Named placeholders differ")
                except ValueError as exc:
                    yield (message.id, str(exc))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("extract", "check", "init", "update", "compile"))
    parser.add_argument("language", nargs="?")
    args = parser.parse_args()
    if args.action in ("extract", "check"):
        catalog = extract_catalog()
        path = LOCALES / "messages.pot"
        if args.action == "extract":
            save_po(path, catalog)
        elif not check_template(path, catalog):
            parser.error("Missing or outdated messages.pot; run extract with Python 3.12")
        if args.action == "check" and not check_catalogs(catalog):
            parser.error("Incomplete or outdated translation catalogs")
        print(f"{len(catalog)} source messages")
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
            errors.extend(placeholder_errors(catalog))
            if errors:
                parser.error(str(errors))
            with po.with_suffix(".mo").open("wb") as stream:
                write_mo(stream, catalog)


def completeness_errors(template, catalog):
    """Check active message IDs, contexts, plural forms and fuzzy flags."""
    expected = {(m.id, m.context) for m in template if m.id}
    actual = {(m.id, m.context): m for m in catalog if m.id}
    for key in sorted(expected - actual.keys(), key=repr):
        yield f"Missing message: {key!r}"
    for key in sorted(actual.keys() - expected, key=repr):
        yield f"Obsolete message: {key!r}"
    for key in sorted(expected & actual.keys(), key=repr):
        message = actual[key]
        if message.fuzzy:
            yield f"Fuzzy translation: {key!r}"
        targets = message.string if isinstance(message.string, tuple) else (message.string,)
        required = catalog.num_plurals if isinstance(message.id, tuple) else 1
        if len(targets) != required or any(not t or not t.strip() for t in targets):
            yield f"Incomplete translation: {key!r}"


def check_catalogs(template, locales=LOCALES):
    """Check all shipped languages, including accidentally missing catalogs."""
    languages = {"en"}
    languages.update(p.parent.parent.name for p in locales.glob("*/LC_MESSAGES/messages.po"))
    ok = True
    for language in sorted(languages):
        path = locales / language / "LC_MESSAGES" / "messages.po"
        if not path.is_file():
            print(f"{language}: missing catalog")
            ok = False
            continue
        with path.open("rb") as stream:
            catalog = read_po(stream, locale=language)
        errors = list(completeness_errors(template, catalog))
        for error in errors:
            print(f"{language}: {error}")
        print(f"{language}: {len(errors)} completeness errors")
        ok = ok and not errors
    return ok


if __name__ == "__main__":
    main()
