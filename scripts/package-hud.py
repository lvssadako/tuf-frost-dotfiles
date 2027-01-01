"""Construye el instalador del HUD sin archivos personales ni binarios."""
from pathlib import Path
import sys
import zipfile

root=Path(__file__).resolve().parents[1]
dest=Path(sys.argv[1]).resolve()
dest.parent.mkdir(parents=True,exist_ok=True)
lua=(root/'modules/hyprland/.config/hypr/hyprland.lua').read_text()
start='-- >>> TUF Frost Performance'
end='-- <<< TUF Frost Performance'
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
    z.write(root/'scripts/install-hud.py','__main__.py')
    z.write(root/'frost','frost')
    z.write(root/'docs/performance.md','LEEME.md')
    z.writestr('files.txt','')
    z.writestr('media.json','{}')
    z.writestr('shortcut.lua',lua[lua.index(start):lua.index(end)+len(end)]+'\n')
    for f in ('Fuji.png','Teto.png','FrostProfiles.js','FrostPortraits.png','Stats.qml','shell.qml','metrics.py','toggle.py','frame_clock.c'):
        z.write(root/'modules/lucid/.config/quickshell/frosthud'/f,'hud/'+f)
print(dest)
