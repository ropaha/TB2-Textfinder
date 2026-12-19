"""Central Windows executable build for the TB2 tools."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import struct
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
# Direct script execution requires the repository root before project imports.
sys.path.insert(0, str(ROOT))
from tb2.build_identity import identity  # noqa: E402
from tb2.version import APP_VERSION  # noqa: E402
from windows_version import version_resource  # noqa: E402

TARGETS = {
    "textfinder": ("Signum-Textfinder", ()),
    "textcounter": ("Signum-Textcounter", ()),
    "analyzer": ("Signum-Analyzer", ()),
}
RESOURCES = ("images/logo.ico",)


def translation_sources():
    return sorted((ROOT / "locales").glob("*/LC_MESSAGES/messages.po"))


def compile_translations():
    for source in translation_sources():
        language = source.parent.parent.name
        print(f"Compiling translation: {language}", flush=True)
        run([sys.executable, str(ROOT / "tools/translations.py"), "compile", language])
        if not source.with_suffix(".mo").is_file():
            raise RuntimeError(f"Missing compiled translation: {source}")


def command(key, output, work):
    name, hidden = TARGETS[key]
    script = name.replace("-", "_") + ".py"
    for filename in (*RESOURCES, script):
        if not (ROOT / filename).is_file():
            raise FileNotFoundError(ROOT / filename)
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
           "--onefile", "--windowed", "--icon", str(ROOT / "images/logo.ico")]
    for filename in RESOURCES:
        cmd.extend(["--add-data", str(ROOT / filename) + ";" + str(Path(filename).parent)])
    for source in translation_sources():
        catalog = source.with_suffix(".mo")
        destination = catalog.parent.relative_to(ROOT)
        cmd.extend(["--add-data", str(catalog) + ";" + str(destination)])
    cmd.extend(["--add-data", str(work.parent / "help") + ";help"])
    cmd.extend(["--exclude-module", "markdown"])
    cmd.extend(["--add-data", str(work.parent / "build_identity.json") + ";."])
    cmd.extend(["--version-file", str(work / "version_info.txt")])
    for module in hidden:
        cmd.extend(["--hidden-import", module])
    return cmd + ["--name", name, "--distpath", str(output),
                  "--workpath", str(work), "--specpath", str(work),
                  str(ROOT / script)]


def icon_entries(data, group=False):
    reserved, kind, count = struct.unpack_from("<HHH", data)
    if reserved != 0 or kind != 1 or not count:
        raise RuntimeError("Invalid icon directory")
    stride = 14 if group else 16
    if len(data) < 6 + count * stride:
        raise RuntimeError("Truncated icon directory")
    return {(data[p] or 256, data[p+1] or 256)
            for p in range(6, 6 + count * stride, stride)}


def verify_icon(exe):
    import pefile
    expected = {(n, n) for n in (16, 24, 32, 48, 64, 128, 256)}
    source = icon_entries((ROOT / "images/logo.ico").read_bytes())
    print(f"ICO source: {sorted(source)}", flush=True)
    if not expected <= source:
        raise RuntimeError(f"Source icon missing resolutions: {sorted(expected - source)}")
    pe = pefile.PE(str(exe))
    try:
        groups = []
        for entry in pe.DIRECTORY_ENTRY_RESOURCE.entries:
            if entry.id == 14:  # RT_GROUP_ICON
                for group in entry.directory.entries:
                    for language in group.directory.entries:
                        resource = language.data.struct
                        groups.append(icon_entries(pe.get_data(resource.OffsetToData, resource.Size), group=True))
        print(f"{exe.name} embedded icon groups: {groups}", flush=True)
        if not any(expected <= group for group in groups):
            raise RuntimeError(f"{exe.name}: embedded icon resolutions incomplete")
    finally:
        pe.close()


def run(cmd):
    subprocess.run(cmd, cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("targets", nargs="*", metavar="TARGET",
                        help="all, textfinder, textcounter, analyzer")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--local", action="store_true",
                        help="Use the project's virtual environment and install build requirements")
    args = parser.parse_args()
    keys = args.targets or ["all"]
    if any(key not in (*TARGETS, "all") for key in keys):
        parser.error("Unknown build target")
    keys = list(TARGETS) if "all" in keys else list(dict.fromkeys(keys))
    if args.dry_run:
        for key in keys:
            print(subprocess.list2cmdline(command(key, ROOT / "dist" / ".tb2-build-preview" / "output", ROOT / "dist" / ".tb2-build-preview" / key)))
        return
    if os.name != "nt":
        parser.error("Windows is required to build Windows EXEs")
    if sys.version_info < (3, 10):
        parser.error("Python 3.10 or newer is required")
    if args.local:
        if sys.version_info[:2] != (3, 12):
            parser.error("Local EXE builds require Python 3.12. Run py -3.12 packaging/build.py all --local.")
        env = ROOT / ".venv"
        python = env / "Scripts" / "python.exe"
        if not python.is_file():
            run([sys.executable, "-m", "venv", str(env)])
        version = subprocess.check_output(
            [str(python), "-c", "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"],
            cwd=ROOT, text=True).strip()
        if version != "3.12":
            parser.error(f"Existing .venv uses Python {version}; Python 3.12 is required. "
                         "Rename or remove .venv and restart the build.")
        run([str(python), "-m", "pip", "install", "-r", "packaging/requirements-build.txt"])
        run([str(python), str(Path(__file__).resolve()), *keys])
        return
    if importlib.util.find_spec("PyInstaller") is None:
        parser.error("Install packaging/requirements-build.txt first")
    compile_translations()
    copyright_line = next((line for line in (ROOT / "LICENSE").read_text(encoding="utf-8").splitlines() if line.startswith("Copyright ")), None)
    if copyright_line is None:
        raise RuntimeError("Missing copyright notice in LICENSE")
    copyright_notice = copyright_line.replace("(c)", "©")
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    # A fresh staging directory prevents stale executables passing verification.
    # Only this newly created temporary directory is cleaned up.
    with tempfile.TemporaryDirectory(prefix=".tb2-build-", dir=dist) as temp:
        stage = Path(temp)
        from tb2.help_render import render_bundle
        render_bundle(stage / "help")
        branch, commit = identity()
        (stage / "build_identity.json").write_text(json.dumps({"branch": branch, "commit": commit}), encoding="utf-8")
        for key in keys:
            name, _ = TARGETS[key]
            output = stage / "output"
            work = stage / key
            work.mkdir()
            (work / "version_info.txt").write_text(version_resource(key, name, APP_VERSION, branch, commit, copyright_notice), encoding="utf-8")
            cmd = command(key, output, work)
            print(subprocess.list2cmdline(cmd), flush=True)
            run(cmd)
            exe = output / (name + ".exe")
            if not exe.is_file() or exe.stat().st_size == 0:
                raise RuntimeError(f"Missing or empty executable: {exe}")
            verify_icon(exe)
        for key in keys:
            name, _ = TARGETS[key]
            exe = stage / "output" / (name + ".exe")
            destination = dist / exe.name
            os.replace(exe, destination)
            print(f"OK: {destination}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"Build failed: {exc}", file=sys.stderr)
        sys.exit(1)
