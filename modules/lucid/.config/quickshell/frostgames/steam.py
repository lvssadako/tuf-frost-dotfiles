#!/usr/bin/env python3
"""TUF Frost • biblioteca local de Steam y Heroic. No modifica los clientes."""
import hashlib
import json
import os
import re
import runpy
import shutil
import sqlite3
import struct
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
epic = runpy.run_path(str(BASE/'epic.py'))
reader = runpy.run_path(str(BASE.parent/'lucidwidgets/steam-library.py'))
vdf, dig, integer = (reader[x] for x in ('read_vdf','dig','to_int'))
APP = reader['FLATPAK_ID']
ID = re.compile(r'[1-9][0-9]{0,9}')
IGNORE = re.compile(r'^(?:GE-Proton|Proton\b|Steam Linux Runtime|Steamworks Common|SteamVR\b|Steam Controller|Steam Runtime|Steam Play|Steamworks SDK)', re.I)


def home_user(root):
    """Prefer the most recent Steam login. Never mix statistics from users."""
    users = vdf(root/'config/loginusers.vdf').get('users', {})
    if isinstance(users, dict):
        for key, info in users.items():
            if key.isdecimal() and dig(info,'mostrecent') == '1':
                return root/'userdata'/str(integer(key) & 0xffffffff)
    def stamp(path):
        try:
            return path.stat().st_mtime
        except OSError:
            return 0
    paths = [p for p in (root/'userdata').glob('*/config/localconfig.vdf') if p.parents[1].name.isdecimal()]
    if paths:
        return max(paths, key=stamp).parents[1]
    return root/'userdata/0'


def metadata(root, wanted):
    """Read common fields from Steam's sharded appinfo cache (v42).
    Unknown or incomplete records are optional. Never depend on a network call.
    """
    result = {}
    for file in (root/'appcache/appinfo').glob('appinfo_*.vdf'):
        try:
            if file.stat().st_size > 32*1024*1024:
                continue
            buf = file.read_bytes()
            magic, _, _, _, count, index_bytes, _, key_bytes, payload = struct.unpack_from('<9I',buf)
            table = 44 + index_bytes
            start = table + key_bytes
            if magic != 0x0756442a or count*80 > index_bytes or start+payload > len(buf):
                continue
            keys = buf[table:start].decode('utf-8','replace').lower().split('\0')
            for i in range(count):
                num, offset, length = struct.unpack_from('<III',buf,44+80*i)
                appid = str(num)
                if appid not in wanted or length < 40 or offset+length > payload:
                    continue
                record = buf[start+offset+20:start+offset+length]
                if record[:6] != b'\0\0\0\0\0\x02' or struct.unpack_from('<I',record,10)[0]!=num:
                    continue
                fields = {}
                pos = 19
                while pos+5 < len(record) and record[pos] in (1,2):
                    ix = struct.unpack_from('<I',record,pos+1)[0]
                    if ix >= len(keys):
                        break
                    if record[pos] == 1:
                        end = record.find(b'\0',pos+5)
                        if end < 0:
                            break
                        fields[keys[ix]]=record[pos+5:end].decode('utf-8','replace')
                        pos=end+1
                    else:
                        pos+=9
                if fields.get('name'):
                    result[appid]=fields
        except (OSError, ValueError, struct.error):
            continue
    return result


def cached_apps(root):
    """Package catalog is device-wide, NOT a list of account entitlements."""
    file=root/'appcache/packageinfo.vdf'
    try:
        if file.stat().st_size>32*1024*1024:
            return set()
        buf=file.read_bytes()
    except OSError:
        return set()
    ids=set()
    item=re.compile(rb'\x02[0-9]{1,6}\x00(.{4})', re.S)
    for tag in re.finditer(rb'\x00appids\x00',buf):
        pos=tag.end()
        while (entry:=item.match(buf,pos)):
            ids.add(str(struct.unpack('<I',entry[1])[0]))
            pos=entry.end()
    return ids


def achievements(root, user, appid):
    path=user/'config/librarycache'/(appid+'.json')
    try:
        if path.stat().st_size > 12*1024*1024:
            return None
        data=dict(json.loads(path.read_bytes()))['achievements']['data']
        total, done = int(data['nTotal']), int(data['nAchieved'])
        if not 0 <= done <= total or not total:
            return None
        items=[]
        for item in (data.get('vecHighlight') or [])+(data.get('vecUnachieved') or []):
            if not isinstance(item,dict) or len(items)==5:
                break
            name=str(item.get('strName') or 'Logro')
            if not item.get('bAchieved') and item.get('bHidden'):
                name='Logro oculto'
            if any(x['name']==name for x in items):
                continue
            filename=str(item.get('strImage','')).split('/')[-1]
            key=hashlib.sha1(filename.encode(),usedforsecurity=False).hexdigest()
            icon=root/'appcache/achievementscache'/appid/key
            items.append(dict(name=name, unlocked=bool(item.get('bAchieved')),
                              icon=str(icon) if icon.is_file() else ''))
        return dict(total=total,done=done,items=items)
    except (OSError,KeyError,TypeError,ValueError,RecursionError):
        return None


def disks(root):
    folders = vdf(root/'steamapps/libraryfolders.vdf').get('libraryfolders') or vdf(root/'config/libraryfolders.vdf').get('libraryfolders') or {}
    paths={root:{}}
    for entry in folders.values() if isinstance(folders,dict) else []:
        raw=entry if isinstance(entry,str) else dig(entry,'path')
        if isinstance(raw,str) and raw.startswith('/'):
            paths[Path(raw).resolve()]=dig(entry,'apps') or {}
    installed, offline, missing = {}, {}, []
    for path, apps in paths.items():
        directory=path/'steamapps'
        disk=path.parent.name if path.name.lower()=='steamlibrary' else path.name
        try:
            files=list(directory.iterdir())
        except OSError:
            missing.append(disk)
            if isinstance(apps,dict):
                offline.update({k:(disk,integer(v)) for k,v in apps.items() if ID.fullmatch(k)})
            continue
        for file in files:
            match=re.fullmatch(r'appmanifest_([1-9][0-9]{0,9})\.acf',file.name)
            if not match:
                continue
            m=vdf(file).get('appstate') or {}
            if dig(m,'appid')!=match[1] or not integer(dig(m,'stateflags')) & 4:
                continue
            installed[match[1]]=m
    return installed,offline,missing


def usb_drives(missing):
    """Only offer unmounted USB partitions with a unique label matching Steam."""
    if not missing or not shutil.which('udisksctl'):
        return {}
    try:
        info=subprocess.run(['lsblk','--json','--tree','--output','PATH,LABEL,TYPE,FSTYPE,MOUNTPOINT,TRAN'],
                            capture_output=True,check=True,timeout=3)
        nodes=json.loads(info.stdout)['blockdevices']
        candidates={}
        for parent in nodes:
            if parent.get('tran')!='usb':
                continue
            for part in parent.get('children',[]):
                label=part.get('label')
                if label not in missing or part.get('type')!='part':
                    continue
                candidates.setdefault(label,[]).append(part)
        return {label:parts[0]['path'] for label,parts in candidates.items()
                if len(parts)==1 and not parts[0].get('mountpoint')
                and parts[0].get('fstype') in ('btrfs','ext4','ntfs','exfat','xfs','vfat')
                and re.fullmatch('/dev/[a-zA-Z0-9._-]+',parts[0]['path'])}
    except (ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError):
        return {}


def mount_drive(label,missing):
    path=usb_drives(missing).get(label)
    if not path:
        raise ValueError('Unidad no disponible. Pulsa F5.')
    try:
        subprocess.run(['udisksctl','mount','--block-device',path],check=True,capture_output=True,timeout=45)
    except (OSError,subprocess.SubprocessError):
        raise ValueError('No se pudo montar la unidad. Ábrela en Archivos y pulsa F5.') from None
    data=scan([])
    data['mounted']=label
    return data


def artwork(root,user,appid):
    art=reader['artwork'](str(root),appid)
    for key,suffix in [('capsule','p'),('hero','_hero'),('header',''),('logo','_logo')]:
        for ext in ('.png','.jpg','.webp'):
            local=user/'config/grid'/(appid+suffix+ext)
            if local.is_file():
                art[key]=str(local)
                break
    return art


def preferences(user,edit):
    folder=Path(os.environ.get('XDG_STATE_HOME') or Path.home()/'.local/state')/'tuf-frost/gaming'
    dbpath=folder/(user.name+'.sqlite3')
    if not dbpath.exists() and not edit:
        return {}
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    db=sqlite3.connect(dbpath)
    try:
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS library(id TEXT PRIMARY KEY, favorite INTEGER DEFAULT 0, pending INTEGER DEFAULT 0, shelf TEXT DEFAULT '')")
            if edit:
                field, appid, *value=edit
                db.execute("INSERT OR IGNORE INTO library(id) VALUES(?)",(appid,))
                if field in ('favorite','pending'):
                    db.execute(f"UPDATE library SET {field}=1-{field} WHERE id=?",(appid,))
                elif field=='shelf':
                    db.execute("UPDATE library SET shelf=? WHERE id=?",(value[0].strip()[:42],appid))
            return {i:dict(favorite=bool(f),pending=bool(p),shelf=s) for i,f,p,s in db.execute('SELECT * FROM library')}
    finally:
        db.close()


def collect(root,edit=(),widget=False):
    user=home_user(root)
    history=dig(vdf(user/'config/localconfig.vdf'),'userlocalconfigstore','software','valve','steam','apps') or {}
    compat=dig(vdf(root/'config/config.vdf'),'installconfigstore','software','valve','steam','compattoolmapping') or {}
    installed,offline,missing=disks(root)
    played={k:v for k,v in history.items() if ID.fullmatch(k) and integer(dig(v,'playtime'))>0}
    ids=set(installed)|set(offline)|set(played)
    extra=set() if widget else cached_apps(root)-ids
    meta=metadata(root,ids | extra)
    ids.update(k for k in extra if meta.get(k,{}).get("type","").lower()=="game"
               and (root/"appcache/librarycache"/k).is_dir())
    if edit and (len(edit)<2 or edit[1] not in ids):
        raise ValueError('Juego no disponible')
    prefs=preferences(user,edit)
    games=[]
    for k in sorted(ids):
        m=installed.get(k,{})
        info=meta.get(k,{})
        name=dig(m,'name') or info.get('name','')
        if not isinstance(name,str) or IGNORE.match(name) or info.get('type','game').lower() not in ('game','demo','application','mod','beta'):
            continue
        art=artwork(root,user,k)
        if not name and k not in offline and not (art['capsule'] or art['header']):
            continue
        disk,size=offline.get(k,('',0)) if k not in installed else ('',0)
        tool=dig(compat,k,'name') or ''
        oslist=info.get('oslist','').split(',')
        if not tool and 'linux' not in oslist:
            tool=dig(compat,'0','name') or ''
        game=dict(id=k,platform='steam',cached=k in extra,name=name or 'Steam · '+k,installed=k in installed,offline=disk,
                  size=integer(dig(m,'sizeondisk')) or size,playtime=integer(dig(history,k,'playtime')),
                  lastPlayed=integer(dig(history,k,'lastplayed')) or integer(dig(m,'lastplayed')),
                  compatibility=tool or ('Linux nativo' if 'linux' in oslist else 'Automática'),
                  achievements=None if widget else achievements(root,user,k),**art, **prefs.get(k,{}))
        games.append(game)
    games.sort(key=lambda g:(-g['lastPlayed'],g['name'].casefold()))
    return dict(found=True,games=games,missing=missing)


def scan(args):
    raw,flat=reader['find_root']()
    verb=args[0] if args else ''
    action=verb in ('play','install','open')
    widget=verb=='widget'
    edit=args if verb in ('favorite','pending','shelf') else ()
    if args and not widget and len(args)<2:
        raise ValueError('Falta el identificador')
    epic_edit=edit and edit[1].startswith('epic:')
    data=(collect(Path(raw),() if epic_edit else edit,widget=widget)
          if raw else dict(found=False,games=[],missing=[]))
    games=data['games']
    extra=epic['inventory']()
    if epic_edit and not any(game['id']==edit[1] for game in extra):
        raise ValueError('Juego de Epic no disponible')
    prefs=preferences(Path('epic'),edit if epic_edit else ()) if extra else {}
    for game in extra:
        game.update(prefs.get(game['id'],{}))
    games.extend(extra)
    games.sort(key=lambda g:(-g['lastPlayed'],g['name'].casefold()))
    missing=sorted(set(data['missing']) | {g['offline'] for g in extra if g['offline']})
    data.update(found=bool(raw or extra),missing=missing,
                mountable=[] if widget or action else sorted(usb_drives(missing)))
    if verb=='mount':
        return mount_drive(args[1],missing)
    launcher=['flatpak','run',APP] if flat else ['steam'] if shutil.which('steam') else ['xdg-open']
    if widget:
        data['games']=[g for g in games if g['installed']] or games[:12]
        data['launch']=launcher if raw else []
    if action:
        game=next((g for g in games if g['id']==args[1]),None)
        if not game:
            raise ValueError('Actualiza la biblioteca')
        if game['platform']=='epic':
            command=epic['command'](game,verb)
        else:
            if verb=='play' and not game['installed']:
                raise ValueError('El juego ya no está disponible')
            if verb=='install' and (game['installed'] or game['offline'] or game['cached']):
                raise ValueError('Comprueba la unidad en Steam')
            uri={'play':'steam://rungameid/','install':'steam://install/','open':'steam://nav/games/details/'}[verb]
            command=launcher+[uri+game['id']]
        subprocess.Popen(command,start_new_session=True,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        return dict(action=verb,platform=game['platform'])
    return data


if __name__=='__main__':
    os.umask(0o077)
    try:
        print(json.dumps(scan(sys.argv[1:]),ensure_ascii=False))
    except (ValueError,OSError,sqlite3.Error,IndexError,TypeError) as e:
        print(json.dumps({'error':str(e)}))
