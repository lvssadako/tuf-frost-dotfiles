"""Ejecutado al cambiar el tema de Lucid. No modifica settings.json."""
from pathlib import Path
import os, sys, tempfile, json, re
dest=Path(sys.argv[1])
def colors(name):
    src=dest/(name+'.json')
    if src.is_symlink() or not src.is_file(): raise ValueError('Revisa '+str(src))
    data=src.read_bytes()
    v=json.loads(data)
    if v.get('base')!='dark' or len(v.get('colors',{}))!=17 or not all(re.fullmatch(r'#[a-fA-F0-9]{6}([0-9a-fA-F]{2})?',s) for s in v['colors'].values()):
        raise ValueError('Paleta incompleta '+name)
    return data

def sync():
    current=Path.home()/'.cache/current_theme'
    if not current.is_file(): return
    key=current.read_text().strip()
    if not key: return
    themes={'tuf-kasane-teto':'Teto Carmesí','tuf-miku':'Frost Miku','tuf-asuka':'Frost Asuka','tuf-rei':'Frost Rei'}
    data=colors(themes.get(key,'Fuji Glacial'))
    target=dest/'Frost Auto.json'
    if target.is_symlink(): raise RuntimeError('Se conservó el enlace existente.')
    if target.exists():
        other=target.read_bytes()
        if other==data: return
        if other not in [colors(n) for n in [*themes.values(),'Fuji Glacial'] if (dest/(n+'.json')).is_file()]:
            raise RuntimeError('Frost Auto se modificó. Se conservó el archivo.')
    with tempfile.NamedTemporaryFile(dir=dest, delete=False) as fp:
        fp.write(data)
    os.replace(fp.name,target)
if __name__=='__main__': sync()
