#!/usr/bin/env python3
"""Selector de Teto para Lucid. Solo actúa sobre la sesión del usuario."""
from pathlib import Path
import sys, json, os, subprocess, tempfile, fcntl, shutil

H=Path.home()
APP=Path(__file__).resolve().parent
ID='tuf-kasane-teto'
W=H/'Pictures/wallpapers'/ID
STATE=H/'.local/state'/ID
C=H/'.cache'
BACK=STATE/'anterior.json'
LAST=STATE/'ultimo'
PREF=H/'.config/quickshell/lucidprefs/prefs.json'
THEME=H/'.config/lucid/themes'/ID
KEYS=['current_theme','current_mode','quickshell/matugen.json','current_live_wallpaper','current_wallpaper']
CAT=json.loads((APP/'fondos.json').read_text())

def write(p, text):
    p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile('w',dir=p.parent,delete=False) as f:
        f.write(text)
    os.replace(f.name,p)

def read(p):
    return p.read_text() if p.is_file() else ''

def snapshot():
    return {k:(read(C/k) if (C/k).exists() else None) for k in KEYS}

def set_cache(data):
    for k in KEYS:
        if data[k] is None:
            (C/k).unlink(missing_ok=True)
        elif read(C/k)!=data[k] or not (C/k).exists():
            write(C/k,data[k])

def preferred():
    live=read(C/'current_live_wallpaper').split('\n')[0].strip()
    target=live or read(C/'current_wallpaper').strip()
    return next((i for i,d in enumerate(CAT) if str(W/d['file'])==target),-1)

def status():
    active=read(C/'current_theme').strip()==ID
    n=preferred() if active else -1
    last=read(LAST).strip()
    return dict(current=n,active=active,restore=BACK.exists(),last=int(last) if last.isdecimal() and 0 <= int(last) < len(CAT) else 0)

def validate(data):
    wall=Path((data['current_wallpaper'] or '').strip())
    live=(data['current_live_wallpaper'] or '').split('\n')[0].strip()
    if not wall.is_file() or (live and not Path(live).is_file()):
        raise RuntimeError('No se encontró el fondo anterior. Revisa los archivos de Lucid.')
    return wall

def show(wall):
    if not shutil.which('awww'):
        raise RuntimeError('No se encontró awww.')
    for cmd in (['awww','query'],['awww','img',str(wall),'--resize','crop','--transition-type','fade','--transition-duration','1','--transition-fps','60']):
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=20)
        if r.returncode: raise RuntimeError('awww no respondió. Abre el selector desde tu sesión de Hyprland. '+r.stderr.strip()[:120])

def available(i):
    item=CAT[i]
    return (W/item['file']).is_file() and ('time' not in item or (APP/'frames'/f'{i+1}.jpg').is_file())

def change(action):
    prev=snapshot()
    current=status()
    if action=='toggle':
        action='off' if current['restore'] and current['active'] else str(current['last']+1 if available(current['last']) else 1)
    if action=='next':
        options=[(current['current']+j)%len(CAT) for j in range(1,len(CAT)+1)]
        action=str(next((i+1 for i in options if available(i)),1))
    if action=='off':
        if not BACK.exists(): return
        new=json.loads(BACK.read_text())
    else:
        if action not in [str(i+1) for i in range(len(CAT))]:
            raise RuntimeError('Elige un número de 1 a 16, next, toggle u off.')
        n=int(action)-1
        path=W/CAT[n]['file']
        if not path.is_file(): raise RuntimeError('Falta el archivo '+path.name)
        live=path.suffix=='.mp4'
        if live and not json.loads(read(PREF) or '{}').get('liveWallpapers',True):
            raise RuntimeError('Activa los fondos animados en Ajustes de Lucid → Tema.')
        pic=APP/'frames'/f'{n+1}.jpg' if live else path
        new=dict(zip(KEYS,[ID,'dark',(THEME/'quickshell.json').read_text(),
                           (str(path) if live else '')+'\n'+str(pic)+'\n',str(pic)]))
        if not current['restore'] and not current['active']:
            validate(prev)
            if not prev['quickshell/matugen.json']: raise RuntimeError('Lucid aún no ha cargado su paleta.')
    target=validate(new)
    need_backup=action!='off' and not current['restore'] and not current['active']
    if need_backup: write(BACK,json.dumps(prev))
    try:
        show(target)
    except Exception:
        if need_backup: BACK.unlink(missing_ok=True)
        raise
    try:
        set_cache(new)
        if action!='off': write(LAST,str(n))
        else: BACK.unlink()
    except Exception:
        set_cache(prev)
        show(validate(prev))
        if need_backup: BACK.unlink(missing_ok=True)
        raise

def run():
    cmd=sys.argv[1] if len(sys.argv)>1 else 'gui'
    if cmd=='gui':
        env=dict(os.environ,TETO_INITIAL=json.dumps(status()),TETO_APP=str(APP),TETO_CATALOG=json.dumps([dict(row,available=available(i)) for i,row in enumerate(CAT)]))
        os.execvpe('qs',['qs','-p',str(APP/'Selector.qml')],env)
    if cmd!='status':
        STATE.mkdir(parents=True,exist_ok=True)
        with (STATE/'lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            change(cmd)
    print(json.dumps(status()))

if __name__=='__main__':
    try: run()
    except Exception as ex:
        print(str(ex),file=sys.stderr)
        sys.exit(1)
