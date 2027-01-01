#!/usr/bin/env python3
"""Frost Modes. Keep the original Teto command, catalogue and restore point."""
import motion
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from gallery import WEB, locate, sync

HOME = Path.home()
APP = Path(__file__).resolve().parent
STATE = HOME / '.local/state/tuf-kasane-teto'
BACK = STATE / 'anterior.json'
NAGI = HOME / '.local/state/tuf-frost/nagi-1/session.json'
RETURN = STATE / 'nagi-return.json'
CACHE = HOME / '.cache'
PREF = HOME / '.config/quickshell/lucidprefs/prefs.json'
KEYS = ('current_mode', 'quickshell/matugen.json', 'current_wallpaper',
        'current_live_wallpaper', 'current_theme')
MODES = {
    'teto': ('tuf-kasane-teto', 'Kasane Teto', 'Carmine', '14-Sapporo.png'),
    'miku': ('tuf-miku', 'Hatsune Miku', 'Sea glass', 'miku.webp'),
    'asuka': ('tuf-asuka', 'Asuka Langley', 'Amber', 'asuka.webp'),
    'rei': ('tuf-rei', 'Rei Ayanami', 'Periwinkle', 'rei.webp'),
}


ORIGINALS = {
    'teto': ('14-Sapporo.png', '11-Enoshima.png', '13-Kioto.png'),
    'miku': ('miku.webp', 'miku-2.webp', 'miku-3.webp'),
    'asuka': ('asuka.webp', 'asuka-2.webp', 'asuka-3.webp'),
    'rei': ('rei.webp', 'rei-2.webp', 'rei-3.webp'),
}
TITLES = {
    'miku': ('Coastline', 'Record store', 'Hydrangeas'),
    'asuka': ('Sunset', 'Last train', 'Autumn reading'),
    'rei': ('Snowfall', 'Aquarium', 'White cosmos'),
}


def read(path):
    return path.read_text() if path.is_file() else None


def write(path, value):
    if read(path) == value:
        return
    if value is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as f:
        f.write(value)
    try:
        os.replace(f.name, path)
    finally:
        Path(f.name).unlink(missing_ok=True)


def folder(key):
    return HOME / 'Pictures/wallpapers' / MODES[key][0]


def palette(key):
    return HOME / '.config/lucid/themes' / MODES[key][0] / 'quickshell.json'


def last_file(key):
    return STATE / ('ultimo' if key == 'teto' else 'last-' + key)


def catalog(key):
    directory = folder(key)
    rows = []
    names = set()
    if key == 'teto':
        for index, item in enumerate(json.loads((APP / 'fondos.json').read_text())):
            name = item['file']
            names.add(name)
            path = directory / name
            live = path.suffix.lower() == '.mp4'
            still = APP / 'frames' / f'{index+1}.jpg' if live else path
            if path.is_file() and still.is_file():
                rows.append(dict(n=index, name=name, title=item['title'],
                                 live=live, still=str(still)))
    first = MODES[key][3]
    files = sorted(directory.glob('*'), key=lambda p: (p.name != first, p.name.lower()))
    for path in files:
        if (path.name.startswith('.') or path.name in names or not path.is_file()
                or path.suffix.lower() not in {'.jpg', '.jpeg', '.webp', '.png'}
                or any(c in path.name for c in '\n\r')):
            continue
        rows.append(dict(n=(16 + len([r for r in rows if r['n'] >= 16])
                            if key == 'teto' else len(rows)), name=path.name,
                         title=path.stem.replace('-', ' '), live=False, still=str(path)))
    for row in rows:
        row.update(archive=row['name'] not in ORIGINALS[key], web=False)
        if not row['archive'] and key in TITLES:
            row['title'] = TITLES[key][ORIGINALS[key].index(row['name'])]
    for entry in WEB[key]:
        path = locate(directory, entry)
        if not path:
            continue
        row = next((r for r in rows if r['still'] == str(path)), None)
        if not row:
            row = dict(n=2000000 + entry['id'], name='web-' + str(entry['id']),
                       title=entry['title'], live=False, still=str(path))
            rows.append(row)
        row.update(archive=False, web=True, source=entry['source'], credit=entry['credit'])
    for extra in motion.entries(key,directory):
        if not extra.get('ready',True):
            continue
        old=next((r for r in rows if r['live'] and str(directory/r['name'])==extra['video']),None)
        if old:
            old.update(web=True,archive=False,source=extra['source'],credit=extra['credit'])
        else:
            rows.append(extra)
    return rows


def wallpaper(key, row):
    return row.get('video', str(folder(key) / row['name'])) if row['live'] else row['still']


def snapshot():
    return {k: read(CACHE / k) for k in KEYS}


def validate(data):
    for k in KEYS:
        if k not in data or not isinstance(data[k], (str, type(None))):
            raise ValueError('Incomplete desktop backup.')
    wall = Path((data['current_wallpaper'] or '').strip())
    video = (data['current_live_wallpaper'] or '').split('\n')[0].strip()
    if not wall.is_file() or (video and not Path(video).is_file()):
        raise ValueError('Wallpaper missing. Choose a wallpaper in Lucid first.')
    if not isinstance(json.loads(data['quickshell/matugen.json'] or 'null'), dict):
        raise ValueError('Wait for Lucid to load its palette.')
    return wall


def current(data):
    theme = (data['current_theme'] or '').strip()
    return next((k for k, v in MODES.items() if v[0] == theme), '')


def visible_path(data):
    video = (data['current_live_wallpaper'] or '').split('\n')[0].strip()
    return video or (data['current_wallpaper'] or '').strip()


def initial(key, rows, data, live):
    last = read(last_file(key)) or ''
    if key == current(data):
        for r in rows:
            if (live or not r['live']) and wallpaper(key, r) == visible_path(data):
                return r
    allowed = [r for r in rows if live or not r['live']]
    return next((r for r in allowed if (str(r['n']) if key == 'teto' else r['name']) == last),
                next((r for r in allowed if r['name'] == MODES[key][3]), allowed[0] if allowed else None))


def live_enabled():
    return json.loads(read(PREF) or '{}').get('liveWallpapers', True)


def status():
    data = snapshot()
    key = current(data)
    number = next((r['n'] for r in catalog(key)
                   if wallpaper(key, r) == visible_path(data)), -1) if key else -1
    last = read(last_file('teto')) or '0'
    return dict(mode=key, active=bool(key), current=number,
                last=int(last) if last.isdecimal() else 0,
                restore=bool(key) and (BACK.is_file() or (RETURN.is_file() and NAGI.is_file())))


def show(wall):
    if not shutil.which('awww'):
        raise RuntimeError('awww is required.')
    for cmd in (['awww', 'query'], ['awww', 'img', str(wall), '--resize', 'crop',
                 '--transition-type', 'fade', '--transition-duration', '0.55',
                 '--transition-fps', '60']):
        p = subprocess.run(cmd, capture_output=True, timeout=20)
        if p.returncode:
            raise RuntimeError('awww could not set the wallpaper. Check your Hyprland session.')


def transition(old, new, state_changes):
    wall = validate(new)
    updates = {CACHE / k: new[k] for k in KEYS}
    updates.update(state_changes)
    before = {p: read(p) for p in updates}
    changed = []
    try:
        show(wall)
        for p, value in updates.items():
            if value != before[p]:
                write(p, value)
                changed.append(p)
    except BaseException:
        for p in reversed(changed):
            write(p, before[p])
        prior = Path((old['current_wallpaper'] or '').strip())
        if prior.is_file() and prior != wall:
            try:
                show(prior)
            except Exception:
                pass
        raise


def change(cmd):
    old = snapshot()
    active = current(old)
    # A visit from Nagi can sit on top of an older Teto -> Global backup.
    nested = NAGI.exists() and RETURN.exists()
    if cmd == 'toggle':
        cmd = 'off' if active else 'teto'
    if cmd == 'off':
        backup = RETURN if nested else BACK
        if not active:
            return
        if not backup.is_file():
            raise RuntimeError('No prior desktop saved. Select the global theme in Lucid.')
        transition(old, json.loads(backup.read_text()), {backup: None})
        return
    live = live_enabled()
    if cmd == 'next':
        key = active or 'teto'
        options = [r for r in catalog(key) if live or not r['live']]
        if not options:
            raise RuntimeError('No wallpaper available for this mode.')
        i = next((i for i, r in enumerate(options) if active and
                  wallpaper(key, r) == visible_path(old)), -1)
        row = options[(i + 1) % len(options)]
    else:
        key, sep, name = cmd.partition(':')
        if cmd.isdecimal():
            key = 'teto'
            row = next((r for r in catalog(key) if r['n'] == int(cmd) - 1), None)
        elif key in MODES:
            if sep and name.startswith('live-'):
                target = next((r for r in motion.entries(key,folder(key)) if r['name']==name),None)
                if target and live:
                    motion.fetch(target)
            options = catalog(key)
            row = (next((r for r in options if r['name'] == name), None) if sep
                   else initial(key, options, old, live))
        else:
            raise ValueError('Use teto, miku, asuka, rei, next, off or status.')
        if not row:
            raise RuntimeError('Wallpaper unavailable. Check the mode folder.')
    if row['live'] and not live:
        raise RuntimeError('Enable live wallpapers in Lucid first.')
    video = row.get('video', str(folder(key) / row['name'])) if row['live'] else ''
    new = dict(current_theme=MODES[key][0], current_mode='dark',
               current_wallpaper=row['still'],
               current_live_wallpaper=video+'\n'+row['still']+'\n')
    new['quickshell/matugen.json'] = palette(key).read_text()
    changes = {last_file(key): str(row['n']) if key == 'teto' else row['name']}
    if not active:
        validate(old)
        if (old['current_theme'] or '').strip() == 'tuf-nagi' and NAGI.exists():
            changes[RETURN] = json.dumps(old)
        else:
            changes[BACK] = json.dumps(old)
            changes[RETURN] = None
    transition(old, new, changes)


def gui_data():
    live = live_enabled()
    profiles = []
    for key, (_, title, tone, cover) in MODES.items():
        rows = catalog(key)
        folder(key).mkdir(exist_ok=True, parents=True)
        originals = [r for name in ORIGINALS[key] for r in rows if r['name'] == name]
        main = [r for r in rows if r['web'] and not r['live']]
        for i, row in enumerate(originals):
            main.insert(i * 5, row)
        videos=[]
        for video in motion.entries(key,folder(key)):
            if video.get('ready',True):
                video=next(r for r in rows if r['live'] and wallpaper(key,r)==video['video'])
            videos.append(video)
        ordered = [r for r in videos if r['web']]
        for i, row in enumerate(r for r in videos if not r['web']):
            ordered.insert(i*5,row)
        rows = main + ordered + [r for r in rows if r['archive']]
        for row in rows:
            row['url'] = Path(row['still']).as_uri() if row.get('ready',True) else ''
        image = folder(key) / cover
        colors = json.loads(palette(key).read_text())
        profiles.append(dict(key=key, name=title, tone=tone, items=rows,
                             color=colors['primary'], folder=folder(key).as_uri(),
                             cover=image.as_uri() if image.exists() else rows[0]['url'] if rows else ''))
    return dict(profiles=profiles, state=status(), live=live, script=str(APP / 'teto.py'))


def run():
    cmd = sys.argv[1] if len(sys.argv)>1 else 'gui'
    if cmd == 'sync-live':
        sys.exit(motion.sync(folder,sys.argv[2] if len(sys.argv)>2 else None))
    if cmd == 'sync':
        sys.exit(sync(folder))
    if cmd == 'gui':
        # Use a private file instead of passing a large gallery in the environment.
        with tempfile.TemporaryDirectory(prefix='frost-modes-') as tmp:
            path = Path(tmp) / 'catalog.json'
            path.write_text(json.dumps(gui_data(), ensure_ascii=False))
            sys.exit(subprocess.call(['qs', '-p', str(APP / 'Selector.qml')],
                                     env=dict(os.environ, FROST_MODES=str(path))))
    STATE.mkdir(parents=True, exist_ok=True)
    with (STATE / 'lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if cmd != 'status':
            change(cmd)
        info=status()
        if info['active']:
            info['poster']=Path(snapshot()['current_wallpaper'].strip()).as_uri()
        print(json.dumps(info))


if __name__ == '__main__':
    try:
        run()
    except Exception as ex:
        sys.exit(str(ex))
