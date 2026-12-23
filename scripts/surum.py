"""Sürümü doğrula veya bir sonraki sürümü yerel dosyalarda hazırla."""
import argparse
import datetime as dt
import re
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
NUMBER = r"(?:0|[1-9]\d*)"
FORMAT = rf"{NUMBER}\.{NUMBER}\.{NUMBER}"
FILES = {
    "index.html": r'(?<=id="release">v)' + FORMAT + r"(?=</a>)",
    "sw.js": r"(?<=const VERSION = 'kpss-alimlari-v)" + FORMAT + r"(?=')",
}


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def check():
    version = read("VERSION").strip()
    if not re.fullmatch(FORMAT, version, re.ASCII):
        raise SystemExit("VERSION geçersiz")
    for name, pattern in FILES.items():
        if re.findall(pattern, read(name)) != [version]:
            raise SystemExit(f"{name} içindeki sürüm VERSION ile uyuşmuyor")
    notes = re.findall(rf"^## v({FORMAT}) — (.+)$", read("CHANGELOG.md"), re.M)
    versions = [tuple(map(int, n.split("."))) for n, _ in notes]
    if not notes or notes[0][0] != version or versions != sorted(set(versions), reverse=True):
        raise SystemExit("Sürüm geçmişini ve sıralamasını kontrol et")
    return version


def prepare(level, note):
    major, minor, patch = map(int, check().split("."))
    new = {"major": f"{major+1}.0.0", "minor": f"{major}.{minor+1}.0",
           "patch": f"{major}.{minor}.{patch+1}"}[level]
    today = dt.datetime.now(ZoneInfo("Europe/Istanbul"))
    months = "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split()
    date = f"{today.day} {months[today.month-1]} {today.year}"
    files = {name: re.sub(pattern, new, read(name)) for name, pattern in FILES.items()}
    files["VERSION"] = new + "\n"
    files["CHANGELOG.md"] = read("CHANGELOG.md").replace(
        "## v", f"## v{new} — {date}\n\n- {note}\n\n## v", 1)
    for name, content in files.items():
        (ROOT / name).write_text(content, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("level", nargs="?", choices=["patch", "minor", "major"])
    parser.add_argument("note", nargs="?")
    args = parser.parse_args()
    if args.level:
        if not args.note or not args.note.strip() or len(args.note.splitlines()) != 1:
            parser.error("Tek satırlık bir sürüm notu gir")
        prepare(args.level, args.note.strip())
    print("v" + check())
