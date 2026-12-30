"""Local Epic Games inventory from Heroic, with no network or account access."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import shutil
from urllib.parse import urlencode

HEROIC = 'com.heroicgameslauncher.hgl'
APP_NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,159}')


def obj(value):
    return value if isinstance(value,dict) else {}


def read(path):
    try:
        if path.stat().st_size <= 64*1024*1024:
            return obj(json.loads(path.read_bytes()))
    except (OSError,ValueError,RecursionError):
        pass
    return {}


def number(value):
    try:
        return max(0,int(value))
    except (ValueError,TypeError,OverflowError):
        return 0


def timestamp(value):
    try:
        return int(datetime.fromisoformat(str(value)).timestamp())
    except (ValueError,OverflowError,OSError):
        return 0


def installations():
    home=Path.home()
    for root,flat in ((home/'.var/app'/HEROIC/'config/heroic',True),(home/'.config/heroic',False)):
        if root.is_dir():
            yield root,flat


def cached(root,url,portrait=False):
    if not isinstance(url,str) or not url.startswith('https://'):
        return ''
    variants=('?h=800&resize=1&w=600','?h=400&resize=1&w=300','') if portrait else ('',)
    for suffix in variants:
        # Heroic uses the digest of the resized URL as its local image filename.
        filename=hashlib.sha256((url+suffix).encode()).hexdigest()
        path=root/'images-cache'/filename
        if path.is_file():
            return str(path)
    return ''


def entry(root,flat,key,game,install,clock):
    if game.get('runner','legendary')!='legendary' or game.get('is_dlc') or install.get('is_dlc'):
        return None
    title=game.get('title') or install.get('title')
    if not isinstance(title,str) or not title.strip():
        return None
    location=install.get('install_path')
    exe=install.get('executable')
    path=Path(location) if isinstance(location,str) and location.startswith('/') else None
    exe=Path(exe.replace('\\','/')) if isinstance(exe,str) and exe else None
    valid=bool(path and exe and not exe.is_absolute() and '..' not in exe.parts and (path/exe).is_file())
    missing=''
    if path and not valid and path.parts[1:3]==('run','media') and len(path.parts)>=5:
        if not Path(*path.parts[:5]).is_dir():
            missing=path.parts[4]
    cover=cached(root,game.get('art_square'),True)
    wide=cached(root,game.get('art_cover'))
    if not cover:
        for ext in ('.jpg','.png','.webp'):
            icon=root/'icons'/(key+ext)
            if icon.is_file():
                cover=str(icon)
                break
    config=obj(read(root/'GamesConfig'/(key+'.json')).get(key)) if path else {}
    wine=obj(config.get('wineVersion')).get('name')
    tool='Linux nativo' if install.get('platform')=='Linux' else wine or 'Heroic'
    return dict(id='epic:'+key,platform='epic',flatpak=flat,name=title.strip(),cached=False,
                installed=valid,offline=missing,unavailable=bool(path and not valid),
                size=number(install.get('install_size')),playtime=number(clock.get('totalPlayed')),
                lastPlayed=timestamp(clock.get('lastPlayed')),compatibility=str(tool),
                developer=str(game.get('developer') or ''),cloud=game.get('cloud_save_enabled') is True,
                achievements=None,capsule=cover,hero=wide,header=wide,logo=cached(root,game.get('art_logo')))


def inventory():
    found={}
    for root,flat in installations():
        data=read(root/'store_cache/legendary_library.json').get('library')
        items={g['app_name']:g for g in (data if isinstance(data,list) else [])
               if isinstance(obj(g).get('app_name'),str)}
        manifest=root/'legendaryConfig/legendary/installed.json'
        installed=read(manifest)
        clocks=read(root/'store/timestamp.json')
        for key in sorted(items.keys() | installed.keys()):
            if not APP_NAME.fullmatch(key):
                continue
            game=items.get(key,{})
            cur=obj(game.get('install'))
            if cur.get('is_dlc'):
                continue
            local=obj(installed.get(key))
            if not manifest.exists() and game.get('is_installed'):
                local=cur
            item=entry(root,flat,key,game,local,obj(clocks.get(key)))
            previous=found.get(key)
            if item and (not previous or (item['installed'] and not previous['installed'])):
                found[key]=item
    return list(found.values())


def command(game,verb):
    key=game['id'].removeprefix('epic:')
    if not APP_NAME.fullmatch(key):
        raise ValueError('Identificador de Epic inválido')
    if game['flatpak']:
        launcher=['flatpak','run',HEROIC]
    elif shutil.which('heroic'):
        launcher=['heroic']
    else:
        raise ValueError('Abre Heroic y revisa su instalación.')
    if verb=='open':
        return launcher
    if game['unavailable'] or (verb=='play')!=game['installed']:
        raise ValueError('La instalación cambió. Actualiza la biblioteca con F5.')
    # Heroic resolves the game by its Legendary app name. For uninstalled
    # titles the protocol opens Heroic's installation confirmation.
    return launcher+['heroic://launch?'+urlencode({'appName':key,'runner':'legendary'})]
