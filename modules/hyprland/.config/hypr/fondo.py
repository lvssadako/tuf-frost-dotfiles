#!/usr/bin/env python3
"""Lucid 1.21.2 en TUF Frost. Aplica el fondo seleccionado con QuickShell y swaybg."""
import argparse, fcntl, hashlib, json, os, shutil, signal, subprocess, sys, tempfile, time
from pathlib import Path

HOME=Path.home()
HYPR=HOME/'.config/hypr'
QS=HOME/'.config/quickshell'
CACHE=HOME/'.cache'
RUNTIME=Path(os.environ.get('XDG_RUNTIME_DIR','/run/user/'+str(os.getuid())))
PID=RUNTIME/'tuf-frost-swaybg.pid'
WALL=CACHE/'current_wallpaper'
LIVE=CACHE/'current_live_wallpaper'
PICKER=QS/'luciddocks/wallpaper.json'
PREFS=QS/'lucidprefs/prefs.json'
SET=HYPR/'scripts/wallpaper/set-wallpaper.sh'
BG=HYPR/'fondo.py'
SAVE=HOME/'.local/state/tuf-frost/respaldo-fondos-lucid-v1'
VIDEO={'.mp4','.webm','.mkv','.mov','.m4v'}
IMAGES={'.png','.jpg','.jpeg','.webp'}
HASHES={SET:'d8c7157dfb5a2ff6299c6598cc0a1667b7a97050721a613673be4d7ae48018bc',
        BG:'3d607138b13b0702fdf01cec5238e65d07af6cab079ef5a6acfa05564c50d9d0'}
def read(file,default=''):
    try: return file.read_text(encoding='utf-8-sig')
    except FileNotFoundError: return default

def obj(path):
    value=json.loads(read(path,'{}') or '{}')
    if not isinstance(value,dict): raise ValueError('Formato inesperado en '+str(path))
    return value

def write(path,data,mode=0o600):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    if path.is_symlink(): raise RuntimeError('Se conserva el enlace '+str(path))
    with tempfile.TemporaryDirectory(dir=path.parent,prefix='.tuf-fondo-') as folder:
        tmp=Path(folder)/'nuevo'
        tmp.write_bytes(data if isinstance(data,bytes) else data.encode())
        tmp.chmod(mode)
        os.replace(tmp,path)

def check_media(p):
    if not p.is_absolute() or not p.is_file() or '\n' in str(p) or '\r' in str(p):
        raise ValueError('No se localizó el fondo · '+str(p))
    if p.suffix.lower() not in VIDEO|IMAGES: raise ValueError('Formato no compatible · '+p.name)
    if p.suffix.lower() in VIDEO and obj(PREFS).get('liveWallpapers',True) is False:
        raise RuntimeError('Activa Fondos animados en Ajustes de Lucid → Tema.')
    return p

def selected():
    title=obj(PICKER).get('current')
    if title and isinstance(title,str) and Path(title).suffix.lower() in VIDEO:
        return check_media(Path(title))
    raise RuntimeError('Selecciona un fondo en la pestaña Live o proporciona la ruta del video como argumento.')

def layer(name):
    run=subprocess.run(['hyprctl','-j','layers'],capture_output=True,text=True,timeout=4,check=True)
    def has(node):
        if isinstance(node,list): return any(has(v) for v in node)
        if isinstance(node,dict): return node.get('namespace')==name or any(has(v) for v in node.values())
        return False
    return has(json.loads(run.stdout))

def previous():
    # Solo el proceso de swaybg lanzado por TUF, nunca todos los fondos de la sesión.
    try:
        pid=int(read(PID).strip())
        if pid<=1: return None
        proc=Path('/proc')/str(pid)
        if proc.stat().st_uid!=os.getuid() or (proc/'exe').resolve().name!='swaybg': return None
        args=(proc/'cmdline').read_bytes().split(b'\0')
        if args[1:3]!=[b'-c',b'#202b3c']: return None
        return pid
    except (ValueError,OSError): return None

def stop(pid):
    if not pid: return
    try:
        fd=os.pidfd_open(pid)
        try:
            if pid==previous(): signal.pidfd_send_signal(fd,signal.SIGTERM)
        finally: os.close(fd)
    except ProcessLookupError: pass

def still(pic):
    if not shutil.which('swaybg'): raise RuntimeError('No se encontró swaybg.')
    old=previous()
    cmd=['swaybg','-c','#202b3c']
    if pic: cmd+=['-m','fill','-i',str(pic)]
    proc=subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL,start_new_session=True)
    time.sleep(.2)
    if proc.poll() is not None: raise RuntimeError('swaybg no arrancó. Se conserva el proceso anterior.')
    try:
        stop(old)
        write(PID,str(proc.pid))
    except BaseException:
        proc.terminate()
        raise

def frame(video):
    folder=CACHE/'lucid/live-frames'
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    key=hashlib.sha256(f'{video}|{video.stat().st_mtime_ns}'.encode()).hexdigest()[:24]
    pic=folder/('tuf-'+key+'.jpg')
    if pic.is_file() and pic.stat().st_size>0: return pic
    with tempfile.TemporaryDirectory(dir=folder) as td:
        tmp=Path(td)/'inicio.jpg'
        subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(video),'-an','-frames:v','1','-q:v','2',str(tmp)],
                       check=True,timeout=40)
        if not tmp.is_file() or not tmp.stat().st_size: raise RuntimeError('No se pudo extraer el primer fotograma.')
        os.replace(tmp,pic)
    return pic

def wait_player(video):
    for i in range(25):
        if layer('lucid-live'):
            time.sleep(.2)
            if layer('lucid-live'):
                if read(LIVE).split('\n')[0]==str(video): stop(previous())
                print('Capa de video de Lucid detectada ·',video.name)
                print('Usa Win + D para ver el escritorio. El reproductor puede pausarse bajo una ventana maximizada.')
                return True
        time.sleep(.24)
    return False

def apply(path):
    with (RUNTIME/'tuf-lucid-fondo.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        isvideo=path.suffix.lower() in VIDEO
        if isvideo and layer('tuf-live-preview'):
            raise RuntimeError('Termina la prueba --probar con Ctrl+C en su terminal y repite.')
        pic=frame(path) if isvideo else path
        want=(str(path) if isvideo else '')+'\n'+str(pic)+'\n'
        contents={file:file.read_bytes() if file.exists() else None for file in (LIVE,WALL)}
        if not isvideo: still(pic)
        try:
            if isvideo and read(LIVE)==want and not layer('lucid-live'):
                write(LIVE,'\n'+str(pic)+'\n')
                time.sleep(.35)
            write(LIVE,want)
            write(WALL,str(pic))
            if isvideo and not wait_player(path):
                raise RuntimeError('No apareció la capa lucid-live. Comprueba que Lucid esté activo y sal del modo juego.')
        except BaseException:
            if read(LIVE) in (want,'\n'+str(pic)+'\n'):
                for file,data in contents.items():
                    if data is None: file.unlink(missing_ok=True)
                    elif file==LIVE or read(file)==str(pic): write(file,data)
            raise
        print('Fondo solicitado ·',path)

def status():
    for cmd in ['awww','swww','swaybg','ffmpeg','quickshell']:
        print(cmd,'·',shutil.which(cmd) or 'ausente')
    print('Selector ·',obj(PICKER).get('current') or 'vacío')
    print('Video registrado ·',read(LIVE).split('\n')[0] or 'ninguno')
    print('Animaciones habilitadas ·',obj(PREFS).get('liveWallpapers',True))
    print('Proceso estático de TUF ·',previous() or 'inactivo')
    print('Capa de Lucid ·',layer('lucid-live'),'· Prueba temporal ·',layer('tuf-live-preview'))
    print('Modo juego ·', (RUNTIME/'lucid-gamemode').exists())
    print('Selector adaptado ·', 'TUF Frost: solo si faltan' in read(SET))

def follow():
    print('Sigue abierto para aplicar selecciones de Lucid. Ctrl+C termina el seguimiento.',flush=True)
    last=None
    while True:
        try:
            name=obj(PICKER).get('current')
            if name and name!=last:
                time.sleep(.5)
                if obj(PICKER).get('current')!=name: continue
                last=name
                apply(check_media(Path(name)))
        except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as err:
            print('Aviso ·',err,flush=True)
        time.sleep(.75)

def startup():
    video=read(LIVE).split('\n')[0]
    if video and Path(video).is_file() and obj(PREFS).get('liveWallpapers',True):
        # QuickShell lee el estado directamente incluso al iniciar sesión.
        for _ in range(40):
            if layer('lucid-live') or read(LIVE).split('\n')[0]!=video: return
            time.sleep(.4)
    if any(shutil.which(name) and shutil.which(name+'-daemon') for name in ('awww','swww')): return
    for candidate in (WALL,HYPR/'fondo.txt'):
        pic=Path(read(candidate).strip())
        if pic.is_absolute() and pic.is_file():
            still(pic)
            return
    still(None)

def digest(data): return hashlib.sha256(data).hexdigest()

def patched(source):
    mark=b'WALLPAPER="${1:-}"\n'
    if source.count(mark)!=1: raise RuntimeError('Punto de inserción inesperado.')
    branch=b'''# TUF Frost: solo si faltan los dos motores nativos
if ! { command -v awww >/dev/null && command -v awww-daemon >/dev/null; } && ! { command -v swww >/dev/null && command -v swww-daemon >/dev/null; }; then
    [[ -z "${WALL_DEMO:-}" ]] || exit 0
    exec python3 "$HOME/.config/hypr/fondo.py" -- "${1:-}"
fi
'''
    return source.replace(mark,branch+mark)

def change(undo):
    data=Path(__file__).read_bytes()
    if any(p.is_symlink() or not p.is_file() or p.resolve()!=p for p in HASHES):
        raise RuntimeError('Solo se admiten los dos scripts regulares originales de TUF Frost.')
    current={p:p.read_bytes() for p in HASHES}
    modes={p:p.stat().st_mode & 0o777 for p in HASHES}
    if SAVE.exists():
        if SAVE.resolve()!=SAVE: raise RuntimeError('Ruta de respaldo no válida.')
        original={p:(SAVE/p.name).read_bytes() for p in HASHES}
        original_modes={p:(SAVE/p.name).stat().st_mode & 0o777 for p in HASHES}
    else:
        if undo: raise RuntimeError('Aún no hay un respaldo de esta reparación.')
        original=current
        original_modes=modes
    if any(digest(original[p])!=HASHES[p] for p in HASHES):
        raise RuntimeError('Los scripts difieren de TUF Frost y Lucid 1.21.2. No se reemplaza nada. Usa --seguir.')
    newfiles={BG:data,SET:patched(original[SET])}
    if any(current[p] not in (original[p],newfiles[p]) for p in HASHES):
        raise RuntimeError('Hay ediciones posteriores. No se sobrescriben.')
    if not SAVE.exists():
        SAVE.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=SAVE.parent) as tmp:
            backup=Path(tmp)/'originales'
            for p in HASHES: write(backup/p.name,original[p],original_modes[p])
            backup.rename(SAVE)
    target=original if undo else newfiles
    subprocess.run(['bash','-n'],input=target[SET],check=True)
    compile(target[BG],str(BG),'exec')
    print('Respaldo ·',SAVE)
    changed=[]
    try:
        for p in ([SET,BG] if undo else [BG,SET]):
            if p.read_bytes()!=current[p]: raise RuntimeError('Cambios simultáneos. Se cancela.')
            if current[p]!=target[p]:
                write(p,target[p],original_modes[p] if undo else original_modes[p]|0o100)
                changed.append(p)
    except BaseException:
        for p in reversed(changed):
            if p.read_bytes()==target[p]: write(p,current[p],modes[p])
        raise
    print('Scripts originales restaurados.' if undo else 'Reparación del selector instalada.')

def main():
    installed=Path(__file__).resolve()==BG
    ap=argparse.ArgumentParser(description=__doc__)
    g=ap.add_mutually_exclusive_group()
    for flag,helptext in [('diagnostico','Comprueba exclusivamente el estado.'),('seguir','Sigue al selector hasta Ctrl+C sin cambiar scripts.'),
            ('instalar','Respalda y adapta los dos scripts de fondos de TUF Frost.'),
            ('restaurar','Recupera los dos scripts originales.'),('elegir','Elige una imagen desde Zenity.')]:
        g.add_argument('--'+flag,action='store_true',help=helptext)
    ap.add_argument('archivo',nargs='?',help='Ruta del video o imagen. Por defecto usa el video elegido en Lucid.')
    a=ap.parse_args()
    if os.geteuid()==0: raise RuntimeError('Ejecuta sin sudo.')
    if a.restaurar: return change(True)
    if not os.getenv('HYPRLAND_INSTANCE_SIGNATURE') or not shutil.which('hyprctl'):
        raise RuntimeError('Abre Kitty dentro de Hyprland.')
    if a.diagnostico: return status()
    if a.seguir: return follow()
    if a.elegir:
        z=subprocess.run(['zenity','--file-selection','--title=Fondo de TUF Frost',
                          '--file-filter=Imágenes | *.jpg *.jpeg *.png *.webp'],capture_output=True,text=True)
        if z.returncode: return
        p=check_media(Path(z.stdout.rstrip('\n')))
        apply(p)
        write(HYPR/'fondo.txt',str(p))
        return
    if installed and not a.archivo: return startup()
    if a.instalar:
        if not (QS/'LiveWall.qml').is_file() or not (QS/'lucidlive/LiveShell.qml').is_file():
            raise RuntimeError("No se encontró el reproductor de Lucid 1.21.2.")
        for utility in ('swaybg','ffmpeg','bash'):
            if not shutil.which(utility): raise RuntimeError("Falta "+utility+". No se instalaron cambios.")
        if layer('tuf-live-preview'):
            raise RuntimeError("Antes de continuar termina --probar con Ctrl+C.")
        change(False)
    if not installed:
        status()
        if a.instalar and not a.archivo:
            try: selected()
            except (ValueError,RuntimeError):
                print("Elige un video ahora con Win + B → Live.")
                return
    p=check_media(Path(a.archivo).expanduser().absolute()) if a.archivo else selected()
    apply(p)

if __name__=='__main__':
    try: main()
    except KeyboardInterrupt: print('Seguimiento detenido.')
    except (RuntimeError,ValueError,OSError,subprocess.SubprocessError,SyntaxError) as err:
        print('Aviso ·',err,file=sys.stderr)
        sys.exit(1)
