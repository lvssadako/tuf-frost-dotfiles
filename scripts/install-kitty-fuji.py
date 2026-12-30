"""Actualiza exclusivamente el saludo de Kitty. Admite --instalar y --restaurar."""
import argparse
import hashlib
import os
from pathlib import Path
import stat
import sys
import tempfile
import zipfile


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    opts=parser.add_mutually_exclusive_group()
    opts.add_argument('--instalar',action='store_true')
    opts.add_argument('--restaurar',action='store_true')
    args=parser.parse_args()
    if os.geteuid()==0:
        sys.exit('Ejecuta el instalador con tu cuenta, sin sudo.')
    os.umask(0o077)
    dest=Path.home()/'.config/kitty/tuf-fuji/fuji.py'
    saved=Path.home()/'.local/state/tuf-frost/kitty-fuji-1.2/fuji.py'
    original='702c749c52d2f0ace4c998f8b3f328d737b375f59b584aa27a13e7ba6302466c'
    if not dest.is_file() or dest.is_symlink() or dest.parent.is_symlink() or saved.is_symlink():
        sys.exit('No se encontró una instalación compatible de Kitty Fuji.')
    old=dest.read_bytes()
    with zipfile.ZipFile(sys.argv[0]) as package:
        new=package.read('fuji.py')
    if args.restaurar:
        if old!=new or not saved.is_file() or hashlib.sha256(saved.read_bytes()).hexdigest()!=original:
            sys.exit('No hay un respaldo compatible o el saludo se modificó después de instalar.')
        new=saved.read_bytes()
    elif old==new:
        print('Kitty Fuji 1.2 ya está instalado.')
        return
    elif hashlib.sha256(old).hexdigest()!=original:
        sys.exit('Tu saludo es diferente. Se conserva sin cambios.')
    if not (args.instalar or args.restaurar):
        print('Se actualizará únicamente',dest)
        return
    compile(new,str(dest),'exec')
    if args.instalar:
        saved.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        if not saved.exists():
            with saved.open('xb') as handle:
                handle.write(old)
        if saved.read_bytes()!=old:
            sys.exit('Existe un respaldo distinto. No se modificó la configuración.')
        print('Respaldo en',saved)
    with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False) as out:
        tmp=Path(out.name)
        try:
            out.write(new)
            out.flush()
            os.fchmod(out.fileno(),stat.S_IMODE(dest.stat().st_mode)&0o777)
            if dest.read_bytes()!=old:
                sys.exit('El archivo cambió durante la instalación.')
            os.replace(tmp,dest)
        finally:
            tmp.unlink(missing_ok=True)
    print('Kitty Fuji 1.2 instalado.' if args.instalar else 'Saludo anterior restaurado.')
    print('Abre una pestaña nueva de Kitty con Ctrl+Mayús+T.')


if __name__=='__main__':
    try:
        main()
    except (OSError,zipfile.BadZipFile) as error:
        sys.exit('No se completó la operación. '+str(error))
