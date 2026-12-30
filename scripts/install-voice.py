"""TUF Frost Voz 1.1 · configuración opcional de entrada para el A16."""
import configparser, hashlib, json, os, shutil, socket, subprocess, sys, tempfile, time, zipfile
from pathlib import Path
HOME=Path.home()
cfg=Path(os.environ.get('XDG_CONFIG_HOME') or HOME/'.config')
data=Path(os.environ.get('XDG_DATA_HOME') or HOME/'.local/share')
state=Path(os.environ.get('XDG_STATE_HOME') or HOME/'.local/state')/'tuf-frost/voz-1.1'
server=Path(os.environ.get('XDG_RUNTIME_DIR') or f'/run/user/{os.getuid()}')/'EasyEffectsServer'
inputs=data/'easyeffects/input'
frost=data/'tuf-frost/control-2/frost.py'
flag=cfg/'tuf-frost/voz-a16.activa'
voice='TUF Frost - Voz A16'
direct='TUF Frost - Mic directo'
mic='alsa_input.pci-0000_05_00.6.analog-stereo'
port='analog-input-internal-mic'
original='b9bf6901224fa013e821c7fa3356022cb47f3e139f5dcc54b29f30dd1fd4bcd6'
def require(test,msg):
    if not test: raise RuntimeError(msg)
def write(path,b):
    require(not path.is_symlink(),f'Enlace simbólico protegido {path}')
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
        tmp.write(b)
    t=Path(tmp.name)
    try:
        if path.exists(): t.chmod(path.stat().st_mode & 0o777)
        t.replace(path)
    finally:t.unlink(missing_ok=True)
def ipc(q,reply=True):
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
        s.settimeout(3)
        s.connect(str(server))
        s.sendall((q+'\n').encode())
        if not reply:return
        buf=s.recv(4096)
        if not buf and q=='get_last_loaded_preset:input':return ''
        require(buf,'EasyEffects cerró la conexión.')
        return buf.decode().strip()
def current(side='input'):return ipc('get_last_loaded_preset:'+side)
def bypass():
    # EasyEffects 8.2.8 responde 1 (activada) o 2 (desactivada).
    value=ipc('get_global_bypass').strip().lower()
    if value in ('2','0','false','off'):return False
    if value in ('1','true','on'):return True
    return None
def show_bypass(value):
    if value is True:
        print('La omisión global está activa. El perfil se guarda, pero los efectos quedan omitidos.')
        print('Para activar los efectos de entrada y salida usa easyeffects -b 2.')
    elif value is None:
        print('No se reconoció el estado de omisión global. Compruébalo en EasyEffects con easyeffects -b 3.')
    else:
        print('Omisión global desactivada.')
def wake():
    try: current()
    except (FileNotFoundError,ConnectionRefusedError):
        subprocess.Popen(['easyeffects','--hide-window','--service-mode'],start_new_session=True,
                         stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for _ in range(70):
            time.sleep(.15)
            try: current();return
            except (FileNotFoundError,ConnectionRefusedError):pass
        raise RuntimeError('Abre EasyEffects RPM y vuelve a intentar.')
def apply(name):
    require(name and Path(name).name==name and (inputs/(name+'.json')).is_file() and
            '\n' not in name and '\r' not in name,'No encuentro el perfil de entrada guardado.')
    ipc('load_preset:input:'+name,False)
    for _ in range(30):
        time.sleep(.12)
        if current()==name:return
    raise RuntimeError('EasyEffects no confirmó la entrada. Revisa el perfil en Entrada.')
def pulse(*args):
    proc=subprocess.run(['pactl',*args],capture_output=True,timeout=6,encoding='utf-8',
                        errors='replace',env={**os.environ,'LC_ALL':'C.UTF-8','LANGUAGE':'C'})
    if proc.returncode:
        raise RuntimeError(proc.stderr.strip() or 'No fue posible consultar PipeWire con pactl.')
    # Las advertencias de libpulse sobre caracteres de la descripción no invalidan el
    # identificador de la fuente. Conserva los demás avisos y valida el JSON al leerlo.
    for line in proc.stderr.splitlines():
        if not line.startswith('Invalid non-ASCII character: 0x'):print(line,file=sys.stderr)
    return proc.stdout.strip()
def source():
    default=pulse('get-default-source')
    srcs=json.loads(pulse('-f','json','list','sources'))
    item=next((s for s in srcs if s['name']==default),{})
    print('Entrada física esperada' if default==mic else 'Entrada actual',default,item.get('active_port',''))
    if item.get('mute'):print('Micrófono silenciado. Se conserva el silencio.')
    return default==mic and item.get('active_port')==port
def check():
    require(source(),'Elige el micrófono interno del A16 como predeterminado y vuelve a intentar.')
    c=configparser.ConfigParser(interpolation=None,strict=False)
    c.read(cfg/'easyeffects/db/easyeffectsrc')
    section=c['StreamInputs'] if c.has_section('StreamInputs') else {}
    require(not section.get('blocklist','').strip(),'Guarda tus exclusiones de entrada antes de instalar. Usa la importación manual.')
    require(section.get('inputDevice','') in ('',mic) or section.get('useDefaultInput','').lower()=='true',
            'Revisa la entrada seleccionada en EasyEffects.')
    if not flag.exists():
        require(not section.get('plugins','').strip() or section.get('plugins')=='@Invalid()',
                'Se detectaron efectos de entrada personalizados. Guárdalos y usa la importación manual.')
    wake()
    show_bypass(bypass())
def payload():
    with zipfile.ZipFile(sys.argv[0]) as z:
        return {inputs/(n+'.json'):z.read(n+'.json') for n in (voice,direct)}|{frost:z.read('frost.py'),flag:b'1\n',panel:z.read('FrostDualCenter.qml')}
panel=cfg/'quickshell/lucidbar/FrostDualCenter.qml'
oldqml='549902ed4f75526b09719ab3698af0d94affaa3ca62d8708f061b0298519deea'
record=state/'respaldo.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def prior(paths):
    for path,h in ((frost,original),(panel,oldqml)):
        require(path.is_file() and sha(path.read_bytes())==h,'La versión del centro cambió. Se protege '+str(path))
    for p in paths:
        require(not p.is_symlink(),f'Se conserva el enlace {p}')
        if p not in (panel,frost):require(not p.exists(),f'Ya existe {p}. No se sobrescribe.')
def restore_file(p,b):
    if b is None:p.unlink(missing_ok=True)
    else:write(p,b)
def setup():
    files=payload()
    if record.exists():
        require(json.loads(record.read_text()).get("phase")=="ready","Instalación interrumpida. Ejecuta --restaurar antes de continuar.")
        require(all(p.is_file() and p.read_bytes()==b for p,b in files.items()),'Instalación anterior modificada. Revisa '+str(state))
        print('Ya instalado. Usa el selector de Lucid para elegir el perfil.')
        return
    prior(files)
    require(shutil.which('easyeffects') and shutil.which('pactl'),'Se necesitan EasyEffects nativo y pactl.')
    check()
    previous=current()
    if previous in ('Preset not loaded correctly','No preset loaded','None') and not list(inputs.glob('*.json')):
        previous=''
    require(not previous or (Path(previous).name==previous and (inputs/(previous+'.json')).is_file()),'Guarda tu perfil de entrada actual en EasyEffects antes de instalar.')
    output=current('output')
    before={p:p.read_bytes() if p.exists() else None for p in files}
    for p in (panel,frost):write(state/p.name,before[p])
    write(record,json.dumps({'previous':previous,'output':output,'phase':'preparing'}).encode())
    done=[]
    try:
        for p,b in files.items():
            if p==panel:
                apply(voice)
                require(current('output')==output,'La salida cambió durante la instalación. Repite con el modo de audio estable.')
            write(p,b)
            done.append(p)
        write(record,json.dumps({'previous':previous,'output':output,'phase':'ready'}).encode())
    except Exception:
        if (inputs/(direct+'.json')) in done:
            try:
                if current() in (voice,direct) or not previous:apply(previous or direct)
            except Exception:
                print('No pude confirmar la reversión de entrada. Conservé el respaldo. Ejecuta --restaurar.')
                raise
        for p in reversed(done):restore_file(p,before[p])
        record.unlink()
        raise
    print('EasyEffects confirmó la carga de Voz A16. Se mantuvo la salida',output or '(sin perfil)')
    print('Respaldo',state)
    print('Abre el centro de Lucid. Si no aparece la fila Micrófono, cierra sesión y vuelve a entrar.')
def restore():
    require(record.is_file(),'No hay una instalación que restaurar.')
    info=json.loads(record.read_text())
    files=payload()
    backups={frost:(state/frost.name).read_bytes(),panel:(state/panel.name).read_bytes()}
    require(sha(backups[frost])==original and sha(backups[panel])==oldqml,'No se pudo verificar el respaldo.')
    for p,b in files.items():
        require(not p.is_symlink() and (not p.exists() or p.read_bytes() in (b,backups.get(p))),f'Cambios posteriores en {p}. Se conservan.')
    wake()
    if current() in (voice,direct):apply(info['previous'] or direct)
    for p in [flag,frost,panel,inputs/(voice+'.json'),inputs/(direct+'.json')]:
        restore_file(p,backups.get(p))
    record.unlink()
    print('Restaurados los archivos anteriores. Si antes no había perfil, la entrada queda sin efectos. Vuelve a entrar en la sesión si hace falta.')
def status():
    source()
    print('Integración de Lucid', 'instalada' if flag.is_file() else 'inactiva')
    if not server.exists():print('EasyEffects está cerrado.');return
    print('Entrada',current() or 'sin perfil')
    print('Salida',current('output') or 'sin perfil')
    show_bypass(bypass())
    srcs={s['index']:s['name'] for s in json.loads(pulse('-f','json','list','sources'))}
    for stream in json.loads(pulse('-f','json','list','source-outputs')):
        name=stream.get('properties',{}).get('application.name','Aplicación')
        print(name,'→',srcs.get(stream.get('source'),'otra ruta'))
def main():
    import fcntl
    os.umask(0o077)
    actions={'--instalar':setup,'--estado':status,'--restaurar':restore}
    if len(sys.argv)!=2 or sys.argv[1] not in actions:
        print('python3 TUF-Frost-Voz-1.1.zip --instalar | --estado | --restaurar')
        return
    require(os.geteuid()!=0,'Ejecuta como tu usuario, sin sudo.')
    with open(sys.argv[0],'rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        actions[sys.argv[1]]()
if __name__=='__main__':
    try:main()
    except (OSError,RuntimeError,ValueError,KeyError,subprocess.SubprocessError) as e:sys.exit('No se completó la operación. '+str(e))
