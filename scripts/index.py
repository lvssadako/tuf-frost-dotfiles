"""Regenera el listado explícito de archivos que instala frost."""
from pathlib import Path
import subprocess
root = Path(__file__).resolve().parents[1]
paths = subprocess.check_output(['git', 'ls-files', '-z', 'modules'], cwd=root).decode().split('\0')
files = [p for p in paths if p and not p.endswith(('/LICENSE','/CHANGELOG.md','/README.md'))]
(root/'files.txt').write_text('\n'.join(sorted(files))+'\n')
