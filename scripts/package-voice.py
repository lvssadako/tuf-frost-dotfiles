"""Prepara la actualización opcional de Lucid Centros 1.1 para el ASUS A16."""
import sys
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
audio = root / "modules/audio/.local/share"
qs = root / "modules/lucid/.config/quickshell"
files = {
    "__main__.py": root / "scripts/install-voice.py",
    "frost.py": audio / "tuf-frost/control-2/frost.py",
    "FrostDualCenter.qml": qs / "lucidbar/FrostDualCenter.qml",
    "LEEME.md": root / "docs/voz.md",
    "LICENSE": qs / "LICENSE",
}
for name in ("TUF Frost - Mic directo.json", "TUF Frost - Voz A16.json"):
    files[name] = audio / "easyeffects/input" / name
if len(sys.argv) != 2 or Path(sys.argv[1]).suffix != ".zip":
    sys.exit("Uso: python3 scripts/package-voice.py TUF-Frost-Voz-1.1.zip")
target = Path(sys.argv[1]).resolve()
target.parent.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(target, "x", compression=zipfile.ZIP_DEFLATED) as archive:
    for name, src in files.items():
        archive.write(src, name)
print(target)
