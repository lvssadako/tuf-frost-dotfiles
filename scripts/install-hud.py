"""TUF Frost Performance • Alt + R. Sin argumentos solo muestra el plan."""
from pathlib import Path
import argparse
import json
import os
import platform
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import zipfile

HOME=Path.home().resolve()
HUD='.config/quickshell/frosthud/'
LUA='.config/hypr/hyprland.lua'
APPS=('com.valvesoftware.Steam','com.heroicgameslauncher.hgl')
LAYER='vulkan/implicit_layer.d/tuf_frost_clock'
FILES=('Fuji.png','Teto.png','FrostProfiles.js','FrostPortraits.png','Stats.qml','shell.qml','metrics.py','toggle.py','frame_clock.c')


def flatpak_paths():
    # Steam Flatpak usa data -> .local/share y cache -> .cache.
    for app in APPS:
        for data in ('data','.local/share'):
            for ext in ('.json','.so','_i686.json','_i686.so'):
                yield f'.var/app/{app}/{data}/{LAYER}{ext}'


def shortcut(old,block):
    begin,end=block.splitlines()[0],block.splitlines()[-1]
    if block.strip() in old:
        return old
    if begin in old or end in old or re.search(r'''(?i)hl\.bind\s*\(\s*["'](?:alt|mod1)\s*\+\s*r["']''',old):
        raise ValueError('Se conservó una asignación previa de Alt + R. Revisa hyprland.lua.')
    return old+('\n' if old.endswith('\n') else '\n\n')+block


def build(tmp,cache):
    out=tmp/'clock.so'
    subprocess.run(['gcc','-std=c11','-O2','-shared','-fPIC','-fvisibility=hidden',
                    '-pthread','-Wl,-z,relro,-z,now','-DFROST_CACHE='+json.dumps(str(cache),ensure_ascii=False),
                    str(tmp/'hud/frame_clock.c'),'-o',str(out)],check=True,timeout=45)
    return out.read_bytes()


def build32(tmp,cache):
    """Prefer multilib, otherwise link the installed Flatpak i386 glibc."""
    out=tmp/'clock32.so'
    args=['gcc','-std=c11','-m32','-march=i686','-O2','-shared','-fPIC','-pthread',
          '-fvisibility=hidden','-Wl,-z,defs,-z,relro,-z,now',
          '-DFROST_CACHE='+json.dumps(str(cache),ensure_ascii=False),
          str(tmp/'hud/frame_clock.c'),'-o',str(out)]
    if subprocess.run(args,capture_output=True,timeout=45).returncode:
        for root in (HOME/'.local/share/flatpak',Path('/var/lib/flatpak')):
            libs=sorted((root/'runtime/org.freedesktop.Platform.Compat.i386/x86_64').glob('*/active/files/libc.so.6'),reverse=True)
            if libs:
                # Fedora ships architecture-neutral glibc headers but omits
                # the optional list of ENOSYS stubs without glibc-devel.i686.
                # -z defs checks every referenced symbol against the real libc.
                inc=tmp/'include'
                (inc/'gnu').mkdir(exist_ok=True,parents=True)
                (inc/'gnu/stubs-32.h').touch()
                subprocess.run(args+['-nostdlib','-idirafter',str(inc),str(libs[0])],check=True,timeout=45)
                break
        else:
            return None
    data=out.read_bytes()
    if data[:5]!=b'\x7fELF\x01' or data[18:20]!=b'\x03\x00':
        raise ValueError('Se esperaba una biblioteca ELF i386.')
    return data


def plan(tmp,api):
    if platform.machine()!='x86_64':
        raise ValueError('Esta versión requiere Linux x86_64.')
    if not shutil.which('qs'):
        raise ValueError('Falta QuickShell (qs).')
    changes={}
    def add(name,data):
        path=api['child'](HOME,name)
        old,mode=api['snapshot'](path)
        if old!=data:
            changes[name]=((old,mode),(data,mode if mode is not None else 0o600))

    lua=api['child'](HOME,LUA)
    if not lua.is_file():
        raise ValueError('No se encontró ~/.config/hypr/hyprland.lua.')
    patch=shortcut(lua.read_text(),(tmp/'shortcut.lua').read_text())
    for name in FILES:
        add(HUD+name,(tmp/'hud'/name).read_bytes())
    for app in APPS:
        base=HOME/'.var/app'/app
        if not base.is_dir():
            print('Sin datos de',app,'· vuelve a instalar el HUD después de abrir el cliente.')
            continue
        folder=(base/'data').resolve()
        cache=(base/'cache').resolve()
        if folder not in (base/'data',base/'.local/share') or cache not in (base/'cache',base/'.cache'):
            raise ValueError('Ruta de datos no estándar, se conserva '+app)
        if not shutil.which('gcc'):
            raise ValueError('Falta GCC para compilar la capa de Vulkan. Instala gcc y glibc-devel.')
        path=str(folder.relative_to(HOME)/LAYER)
        lib=path+'.so'
        meta={'file_format_version':'1.2.0','layer':{
            'name':'VK_LAYER_TUF_frame_clock','type':'GLOBAL','api_version':'1.4.0',
            'implementation_version':'1','library_arch':'64','library_path':str(HOME/lib),
            'description':'TUF Frost frame timing',
            'disable_environment':{'DISABLE_TUF_HUD':'1'}}}
        add(lib,build(tmp,cache))
        add(path+'.json',(json.dumps(meta,indent=2)+'\n').encode())
        extra=build32(tmp,cache)
        if extra:
            lib32=path+'_i686.so'
            meta['layer'].update(library_arch='32',name='VK_LAYER_TUF_frame_clock_32',library_path=str(HOME/lib32))
            add(lib32,extra)
            add(path+'_i686.json',(json.dumps(meta,indent=2)+'\n').encode())
        else:
            print('Sin runtime de 32 bits. Solo se instalará la capa de 64 bits para',app)
    add(LUA,patch.encode())
    return changes


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--plan',action='store_true')
    mode.add_argument('--instalar',action='store_true')
    mode.add_argument('--restaurar',metavar='ID')
    mode.add_argument('--diagnostico',action='store_true')
    parser.add_argument('--sin-recargar',action='store_true')
    opt=parser.parse_args()
    if os.geteuid()==0:
        raise ValueError('Ejecuta el instalador sin sudo.')
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as t:
        tmp=Path(t)
        with zipfile.ZipFile(sys.argv[0]) as z:
            z.extractall(tmp)
        api=runpy.run_path(str(tmp/'frost'))
        if opt.diagnostico:
            print('Alt + R:', 'configurado' if (tmp/'shortcut.lua').read_text().strip() in (HOME/LUA).read_text() else 'pendiente')
            for app in APPS:
                layer=HOME/'.var/app'/app/'data'/LAYER
                for bits,stem in ((64,str(layer)),(32,str(layer)+'_i686')):
                    ok=all(Path(stem+ext).is_file() for ext in ('.so','.json'))
                    print(app,bits,'OK' if ok else 'sin capa')
            sys.stdout.flush()
            subprocess.run([sys.executable,str(tmp/'hud/metrics.py'),'--once'],check=True)
            return
        if opt.restaurar:
            allowed=set(flatpak_paths())|{HUD+f for f in FILES}|{LUA}
            changes=api['previous'](opt.restaurar,allowed)
            if not changes.keys()<=allowed:
                raise ValueError('El respaldo incluye otros módulos.')
        else:
            changes=plan(tmp,api)
        print('Archivos por cambiar:',len(changes))
        for name in changes:
            print(' ',name)
        if not changes or not (opt.instalar or opt.restaurar):
            return
        if opt.instalar:
            key=api['save'](changes)
            print('Para revertir usa este ZIP con --restaurar',key)
        api['apply'](changes)
        print('HUD instalado.' if opt.instalar else 'Respaldo restaurado.')
    if not opt.sin_recargar and os.getenv('HYPRLAND_INSTANCE_SIGNATURE') and shutil.which('hyprctl'):
        try:
            subprocess.run(['hyprctl','reload'],check=True,timeout=5)
        except (OSError,subprocess.SubprocessError):
            print('No se confirmó la recarga de Hyprland. Reinicia la sesión.')
    print('Cierra por completo Steam y Heroic, vuelve a abrirlos y reinicia el juego.')

if __name__=='__main__':
    try:
        main()
    except (ValueError,KeyError,OSError,subprocess.SubprocessError) as err:
        sys.exit('No se completó la operación. '+str(err))
