"""Biblioteca de Steam y Epic Games para Lucid. Sin argumentos muestra los cambios previstos."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import zipfile


def upgrade_focus(old,temp):
    """Patch only the exact pair of rules shipped by earlier TUF releases."""
    cycle=(temp/'cycle.lua').read_text()
    focus=(temp/'focus.lua').read_text()
    previous_cycle='''    hl.unbind("ALT + TAB")
    hl.unbind("ALT + Tab")
    hl.unbind("ALT + tab")
    hl.bind("ALT + Tab", hl.dsp.window.cycle_next({ next = true }), { description = "Frost | Ventana siguiente" })
    hl.unbind("ALT + SHIFT + TAB")
    hl.unbind("ALT + SHIFT + Tab")
    hl.unbind("ALT + SHIFT + tab")
    hl.bind("ALT + SHIFT + Tab", hl.dsp.window.cycle_next({ next = false }), { description = "Frost | Ventana anterior" })
'''
    previous_focus=focus.splitlines(keepends=True)[0]+'hl.config({ misc = { on_focus_under_fullscreen = 1 } })\n'
    if old.count(previous_cycle)==1 and old.count(previous_focus)==1:
        return old.replace(previous_cycle,cycle).replace(previous_focus,focus)
    if previous_focus in old:
        print('Se conservan los atajos personalizados. Revisa la regla de pantalla completa de Hyprland.')
    return old


def install():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--plan',action='store_true')
    mode.add_argument('--instalar',action='store_true')
    mode.add_argument('--restaurar',metavar='ID')
    parser.add_argument('--sin-abrir',action='store_true',help='No recargar Hyprland ni iniciar la ventana')
    opt=parser.parse_args()
    os.umask(0o077)
    if os.geteuid()==0 or sys.version_info<(3,11):
        raise ValueError('Usa Python 3.11 o posterior, en tu cuenta y sin sudo.')
    home=Path.home()
    q=home/'.config/quickshell'
    with tempfile.TemporaryDirectory() as folder:
        temp=Path(folder)
        with zipfile.ZipFile(sys.argv[0]) as archive:
            archive.extractall(temp)
        lua=Path('.config/hypr/hyprland.lua')
        if not opt.restaurar:
            if not (q/'shell.qml').is_file() or not (q/'lucidwidgets/WidgetBody.qml').is_file():
                raise ValueError('No se encontró Lucid en ~/.config/quickshell.')
            if not shutil.which('qs'):
                raise ValueError('No se encontró QuickShell (qs).')
            for name,original in [('GamesWidget.qml','b9582176e3a7c98c190d2ed3e24e3a015848dd48c6bfb6153567ce91e611fc3c'),
                                  ('steam-library.py','6bb8f9beced2b9e151d3df682ca366e345ebb5a35757aec419efb1d001bd3f96')]:
                live=q/'lucidwidgets'/name
                new=temp/'modules/lucid/.config/quickshell/lucidwidgets'/name
                if live.exists() and live.read_bytes()!=new.read_bytes() and hashlib.sha256(live.read_bytes()).hexdigest() not in (
                        original, '704481da6696e50a64ce240aee099c9d14b2d5597b7c57fcad90891f11feb299' if name=='GamesWidget.qml' else original):
                    raise ValueError('Se conservó una versión distinta de '+name+'. Revisa la integración antes de instalar.')
            if (home/lua).is_file():
                original_lua=(home/lua).read_text()
                old=upgrade_focus(original_lua,temp)
                if '-- >>> TUF Frost Gaming' not in old:
                    if re.search(r"""hl\.bind\(\s*["']SUPER\s*\+\s*G["']""", old, re.I):
                        print('Super+G ya está asignado. Usa el lanzador TUF Frost Gaming.')
                    else:
                        old+='\n'+(temp/'bind.lua').read_text()
                if old!=original_lua:
                    new=temp/'modules/hyprland'/lua
                    new.parent.mkdir(parents=True, exist_ok=True)
                    new.write_text(old)
            for art in ('Fuji','Teto'):
                image=Path('.local/share/tuf-frost/lucid-centers')/(art+'.png')
                if (home/image).is_file():
                    (temp/'modules/lucid'/image).unlink()
        paths=sorted(str(p.relative_to(temp)) for p in (temp/'modules').rglob('*') if p.is_file())
        (temp/'files.txt').write_text('\n'.join(paths)+'\n')
        frost=runpy.run_path(str(temp/'frost'))
        if opt.restaurar:
            changes=frost['previous'](opt.restaurar)
            if any(k not in {str(Path(*Path(s).parts[2:])) for s in paths} | {str(lua)} for k in changes):
                raise ValueError('El respaldo pertenece a otros módulos de TUF Frost.')
        else:
            changes=frost['plan'](frost['NAMES'])
        for name in changes:
            print('  '+name)
        print('Archivos por cambiar:',len(changes))
        if not (opt.instalar or opt.restaurar):
            return
        if opt.instalar and changes:
            key=frost['save'](changes)
            print('Para revertir, usa este mismo ZIP con --restaurar '+key)
        frost['apply'](changes)
    print('Biblioteca de Lucid instalada.' if opt.instalar else 'Respaldo restaurado.')
    if opt.sin_abrir or not os.getenv('WAYLAND_DISPLAY'):
        return
    if str(lua) in changes and os.getenv('HYPRLAND_INSTANCE_SIGNATURE') and shutil.which('hyprctl'):
        try:
            subprocess.run(['hyprctl','reload'],timeout=5,check=True)
        except (subprocess.SubprocessError,OSError):
            print('No se pudo recargar el atajo. Usa el lanzador TUF Frost Gaming.')
    if opt.instalar:
        launcher=q/'frostgames/launcher.py'
        subprocess.Popen([sys.executable,str(launcher)],start_new_session=True,
                         stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)


if __name__=='__main__':
    try:
        install()
    except (OSError,ValueError,KeyError,zipfile.BadZipFile) as exc:
        sys.exit('No se completó la operación. '+str(exc))
