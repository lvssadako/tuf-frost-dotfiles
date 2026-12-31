"""Optional personal downloads. No network access during normal mode switches."""
from pathlib import Path
import json
import re
import subprocess
import tempfile

APP = Path(__file__).resolve().parent
ART = Path.home() / '.local/share/tuf-frost/mode-art'
WEB = json.loads((APP / 'web.json').read_text())


def locate(base, item):
    if 'legacy' in item and (base / item['legacy']).is_file():
        return base / item['legacy']
    for directory in (ART, APP / 'offline'):
        for ext in ('.png', '.jpg'):
            path = directory / (str(item['id']) + ext)
            if path.is_file():
                return path


def sync(folder):
    ART.mkdir(exist_ok=True, parents=True)
    missing = 0
    for key, entries in WEB.items():
        for item in entries:
            old = locate(folder(key), item)
            if old and old.parent != APP / 'offline':
                continue
            url = item['url']
            if not re.fullmatch(r'https://images[0-9]*\.alphacoders\.com/[0-9]+/thumb-1920-[0-9]+\.(?:jpe?g|png)', url):
                raise ValueError('Invalid gallery URL')
            try:
                with tempfile.NamedTemporaryFile(dir=ART, delete=False) as tmp:
                    file = Path(tmp.name)
                try:
                    subprocess.run(['curl', '-q', '-fsS', '--max-time', '15',
                                    '--max-filesize', '20000000', '--proto', '=https',
                                    '-o', str(file), url], check=True, timeout=20)
                    with file.open('rb') as f:
                        sig = f.read(8)
                    if sig == b'\x89PNG\r\n\x1a\n':
                        ext = '.png'
                    elif sig.startswith(b'\xff\xd8\xff'):
                        ext = '.jpg'
                    else:
                        raise ValueError('Unexpected image format')
                    w, h = map(int, subprocess.check_output(
                        ['magick', 'identify', '-format', '%w %h', str(file)], timeout=12).split())
                    if w < 1000 or h < 450 or w*h > 48000000 or (old and w <= 1000):
                        raise ValueError('No higher resolution available')
                    file.replace(ART / (str(item['id']) + ext))
                    print(key, item['title'], w, '×', h)
                finally:
                    file.unlink(missing_ok=True)
            except (OSError, subprocess.SubprocessError, ValueError) as error:
                missing += int(old is None)
                print(key, error, item['source'])
    total = sum(map(len, WEB.values()))
    print(f'{total - missing}/{total} web wallpapers available. Reopen Frost Modes.')
    return int(bool(missing))
