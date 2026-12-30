"""Build the offline, targeted Lucid installer from tracked sources only."""
from pathlib import Path
import sys
import zipfile

root=Path(__file__).resolve().parents[1]
target=Path(sys.argv[1]).absolute()
target.parent.mkdir(parents=True, exist_ok=True)
lua=(root/'modules/hyprland/.config/hypr/hyprland.lua').read_text()
block=lua[lua.index('-- >>> TUF Frost Gaming'):lua.index('-- <<< TUF Frost Gaming')+len('-- <<< TUF Frost Gaming')]
cycle=lua[lua.index('    -- >>> TUF Frost | Cambio de ventana 1.3'):lua.index('    hl.unbind("ALT + F4")')]
focus=lua[lua.index('-- >>> TUF Frost | Mantener maximización'):lua.index('-- <<< TUF Frost | Mantener maximización')]
base='modules/lucid/'
q=base+'.config/quickshell/'
keep={q+'lucidwidgets/'+name for name in ('GamesWidget.qml','steam-library.py')}
keep.add(base+'.local/share/applications/tuf-frost-gaming.desktop')
keep.update(base+'.local/share/tuf-frost/lucid-centers/'+name+'.png' for name in ('Fuji','Teto'))
with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED) as archive:
    archive.write(root/'scripts/install-gaming.py','__main__.py')
    archive.write(root/'frost','frost')
    archive.write(root/'media.json','media.json')
    archive.writestr('bind.lua',block+'\n')
    archive.writestr('cycle.lua',cycle)
    archive.writestr('focus.lua',focus)
    for file in (root/'files.txt').read_text().splitlines():
        if file in keep or (file.startswith(q+'frostgames/') and file.endswith(('.py','.qml','.png','.js'))):
            archive.write(root/file,file)
            keep.discard(file)
    if keep:
        raise SystemExit('Faltan archivos: '+str(keep))
print(target)
