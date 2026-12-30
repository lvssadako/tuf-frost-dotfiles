#!/usr/bin/env python3
# TUF Frost · Steam Discord · v1
"""Actividad de Steam y Proton para Discord de escritorio en Linux.
--instalar solicita el Application ID público de una aplicación tuya.
--estado revisa la detección local sin publicar. --quitar desinstala el servicio.
--excluir APPID omite un juego. --incluir APPID deshace la exclusión.
Solo se usa la conexión local de Discord. Respeta la configuración de privacidad de Discord.
"""
import argparse, json, os, re, select, signal, socket, struct, subprocess, sys, tempfile, time, uuid
from pathlib import Path

HOME=Path.home()
UID=os.getuid()
PROC=Path('/proc')
RUN=Path(os.environ.get('XDG_RUNTIME_DIR') or '/run/user/'+str(UID))
BASE=HOME/'.local/share/tuf-frost/steam-discord'
CONF=Path(os.environ.get('XDG_CONFIG_HOME') or HOME/'.config')
SETTINGS=CONF/'tuf-frost/steam-discord.json'
DAEMON=BASE/'presencia.py'
NAME='tuf-steam-discord.service'
UNIT=CONF/'systemd/user'/NAME
STATE=RUN/'tuf-steam-discord.json'
MARK='# TUF Frost · Steam Discord · v1'
BODY=MARK+"""
[Unit]
Description=TUF Frost - actividad de juegos de Steam en Discord

[Service]
Type=simple
ExecStart=/usr/bin/python3 "%h/.local/share/tuf-frost/steam-discord/presencia.py" --servicio
Restart=on-failure
RestartSec=10
TimeoutStopSec=8
NoNewPrivileges=yes
RestrictAddressFamilies=AF_UNIX
UMask=0077

[Install]
WantedBy=default.target
"""
ROOTS=[HOME/'.var/app/com.valvesoftware.Steam/.local/share/Steam',
       HOME/'.var/app/com.valvesoftware.Steam/data/Steam',
       HOME/'.local/share/Steam',HOME/'.steam/steam',HOME/'.steam/root']
CLIENTS=('com.discordapp.Discord','dev.vencord.Vesktop','com.discordapp.DiscordPTB','com.discordapp.DiscordCanary')
SKIP={'steam','steamwebhelper','steamservice','steam-runtime-s','steam-runtime-l','crashpad_handle',
      'services.exe','explorer.exe','winedevice.exe','rpcss.exe','wineserver','wineserver64','wineboot.exe',
      'plugplay.exe','svchost.exe','conhost.exe','start.exe','winedbg','crashreportclie','unitycrashhandl',
      'epicwebhelper.e','gameoverlayui','fossilize_repla','steamerrorrepor','shadercompilewo','steamclient.exe',
      'bash','sh','zsh','fish','bwrap','pressure-vessel','python3','python','gamemoded','gamemoderun','systemd'}
WAIT=12
POLL=4

def require(test,msg):
    if not test:raise RuntimeError(msg)

def read(p,limit=1024*1024):
    try:
        if p.is_file() and p.stat().st_size<=limit:
            with p.open('rb') as f:return f.read(limit).decode('utf-8','replace')
    except OSError:pass
    return ''

def write(p,data):
    require(not p.is_symlink(),'Se conserva el enlace existente '+str(p))
    p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=p.parent) as td:
        q=Path(td)/'nuevo'
        q.write_text(data,encoding='utf-8')
        q.chmod(0o600)
        os.replace(q,p)

def cfg():
    if not SETTINGS.exists():return {'version':1,'app':'','exclude':[]}
    obj=json.loads(read(SETTINGS))
    require(isinstance(obj,dict) and obj.get('version')==1 and isinstance(obj.get('exclude'),list)
            and isinstance(obj.get('app'),str),'Se conserva la configuración desconocida '+str(SETTINGS))
    return obj

def fields(p):
    return [(k.lower(),re.sub(r'\\(["\\])',r'\1',v)) for k,v in
            re.findall(r'^\s*"([^"\n]+)"[ \t]+"((?:[^"\\\n]|\\.)*)"',read(p,4*1024*1024),re.M)]

def libraries():
    result=set()
    def add(p):
        try:
            if p.is_absolute() and (p/'steamapps').is_dir():result.add((p/'steamapps').resolve())
        except (OSError,RuntimeError,ValueError):pass
    for root in ROOTS:
        add(root)
        for vdf in [root/'steamapps/libraryfolders.vdf',root/'config/libraryfolders.vdf']:
            for k,v in fields(vdf):
                if (k=='path' or k.isdecimal()) and v.startswith('/'):add(Path(v))
    add(Path('/run/media')/HOME.name/'M.2 Ext/SteamLibrary')
    return sorted(result)

def title(text):
    txt=' '.join(''.join(c if c.isprintable() else ' ' for c in text).split())
    return txt.encode()[:120].decode('utf-8','ignore').strip()

def catalog():
    names,dirs={},{}
    for lib in libraries():
        try:
            for f in lib.glob('appmanifest_*.acf'):
                match=re.fullmatch(r'appmanifest_([1-9][0-9]{0,9})\.acf',f.name)
                if not match or f.is_symlink():continue
                props={}
                for k,v in fields(f):props.setdefault(k,v)
                game=match[1]
                name=title(props.get('name',''))
                folder=props.get('installdir','')
                if props.get('appid')!=game or not name or not folder or '/' in folder or folder in ('.','..'):continue
                if re.match(r'^(Steam Linux Runtime|Steamworks Common Redistributables|SteamVR$|Proton(?: |-|$)|GE-Proton|Steam Controller Configs)',name,re.I):continue
                names[game]=name
                dirs[str(lib/'common'/folder)]=game
        except OSError:continue
    return names,dirs

class Index:
    def __init__(self):
        self.deadline=0
        self.names={}
        self.dirs={}
    def update(self,force=False):
        now=time.monotonic()
        if force or now>=self.deadline:
            self.names,self.dirs=catalog()
            self.deadline=now+90

def process_age(d):
    try:
        ticks=int(read(d/'stat',4096).rsplit(')',1)[1].split()[19])
        return ticks/os.sysconf('SC_CLK_TCK')
    except (ValueError,IndexError):return 0

def launch_id(d):
    try:
        with (d/'cmdline').open('rb') as f: cmd=f.read(4096).replace(b'\0',b' ')
        m=re.search(rb'(?:^|[/ ])reaper +SteamLaunch +AppId=([1-9][0-9]{0,9})(?: |$)',cmd)
        if m:return m[1].decode()
    except OSError:pass
    return ''

def in_game(path,dirs):
    marker='/steamapps/common/'
    if marker not in path:return ''
    base,sub=path.split(marker,1)
    return dirs.get(base+marker+sub.split('/',1)[0],'')

def heroic_index():
    entries={}
    for root in [CONF,HOME/'.var/app/com.heroicgameslauncher.hgl/config']:
        for path in [root/'legendary/installed.json', root/'heroic/legendaryConfig/legendary/installed.json',root/'heroic/gog_store/installed.json']:
            try:
                data=json.loads(read(path,8*1024*1024))
                if isinstance(data,dict):data=data.get('installed',data)
                rows=data.values() if isinstance(data,dict) else data
                for item in rows:
                    if not isinstance(item,dict):continue
                    folder=item.get("install_path") or item.get("installPath")
                    name=item.get("title")
                    if isinstance(folder,str) and isinstance(name,str) and folder.startswith("/") and len(Path(folder).parts)>=4:
                        entries[folder.rstrip("/")]=title(name)
            except (ValueError,TypeError,OSError):pass
    return entries

def heroic_game(index):
    if time.monotonic()>getattr(index,"heroic_deadline",0):
        index.heroic_deadline=time.monotonic()+60
        index.heroic=heroic_index()
    for d in PROC.glob("[0-9]*"):
        try:
            if d.stat().st_uid!=UID:continue
            n=read(d/"comm",512).strip().lower()
            if n.startswith("silverpalacecli"):return "Silver Palace"
            if not index.heroic or n in SKIP or any(t in n for t in ["helper","launcher","crash","updater","setup"]):continue
            for field in (["exe","cwd"] if n.endswith(".exe") or "wine" in n else ["exe"]):
                value=os.readlink(d/field)
                for folder,name in index.heroic.items():
                    if value==folder or value.startswith(folder+"/"):return name
        except OSError:pass
    return ""

def detect(index):
    index.update()
    games={}
    unknown=set()
    sober=False
    for d in PROC.iterdir():
        if not d.name.isdecimal():continue
        try:
            if d.stat().st_uid!=UID:continue
            comm=read(d/'comm',512).strip().lower()
            if comm in ('sober','sober.exe','robloxplayerbet','robloxplayer'):sober=True
            if not comm or comm in SKIP:continue
            aid=''
            if comm in ('reaper','steam-launch-wr','steam-launcher'):
                aid=launch_id(d)
                if aid and aid not in index.names:unknown.add(aid)
            if not aid:
                try:exe=os.readlink(d/'exe')
                except OSError:exe=''
                aid=in_game(exe,index.dirs)
                if not aid and (comm.endswith('.exe') or Path(exe).name in ('wine','wine64','wine-preloader','wine64-preloader')):
                    try:aid=in_game(os.readlink(d/'cwd'),index.dirs)
                    except OSError:pass
            if aid:
                start=process_age(d)
                if start:games[aid]=min(games.get(aid,start),start)
        except (OSError,ValueError):continue
    if unknown and time.monotonic()>index.deadline-75:index.update(True)
    return {i:v for i,v in games.items() if i in index.names},sober

def endpoints():
    bases=[RUN]
    for app in CLIENTS:bases.extend([RUN/'app'/app,RUN/'.flatpak'/app/'xdg-run'])
    seen=set()
    for i in range(10):
        for base in bases:
            p=base/('discord-ipc-'+str(i))
            try:
                if not p.is_socket() or p.stat().st_uid!=UID:continue
                dest=p.resolve()
                if dest not in seen and dest.is_relative_to(RUN):
                    seen.add(dest)
                    yield dest
            except (OSError,RuntimeError):pass

def connections():
    # Los extremos aceptados de sockets UNIX aparecen en estado 03.
    # Solo se cuentan las conexiones locales de Discord del usuario.
    try:
        count=0
        with (PROC/'net/unix').open(errors='replace') as stream:
            for line in stream:
                row=line.rstrip().split(None,7)
                if len(row)!=8 or row[5]!='03':continue
                if row[7].startswith(str(RUN)+'/') and re.search(r'/discord-ipc-[0-9]$',row[7]):count+=1
        return count
    except OSError:return None

def eligible(games,sober,blocked,connections_now,own):
    if sober:return None,'Pausa mientras se ejecuta Sober'
    if not games:return None,'Esperando un juego de Steam'
    if len(games)>1:return None,'Hay varios juegos abiertos. En pausa para evitar un título incorrecto'
    chosen=next(iter(games))
    if chosen in blocked:return None,'Juego excluido por el usuario'
    if connections_now is None:return None,'No se puede comprobar la actividad local de Discord'
    if connections_now>int(own):return None,'Otra conexión RPC activa. Se da prioridad a esa aplicación'
    return chosen,''

def packet(op,obj):
    data=json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode('utf-8')
    return struct.pack('<II',op,len(data))+data

def exact(sock,size):
    parts=bytearray()
    while len(parts)<size:
        chunk=sock.recv(size-len(parts))
        if not chunk:raise ConnectionError('Discord se desconectó')
        parts.extend(chunk)
    return bytes(parts)

class Rpc:
    def __init__(self,endpoint,app):
        self.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        self.sock.settimeout(3)
        try:
            self.sock.connect(str(endpoint))
            self.sock.sendall(packet(0,{'v':1,'client_id':app}))
            self.wait(None)
        except BaseException:
            self.sock.close()
            raise
    def receive(self):
        op,size=struct.unpack('<II',exact(self.sock,8))
        require(size<=1024*1024,'Respuesta local demasiado grande')
        raw=exact(self.sock,size)
        if op==2:raise ConnectionError('Discord cerró la conexión. Comprueba el Application ID')
        if op==3:
            self.sock.sendall(struct.pack('<II',4,size)+raw)
            return {}
        if op!=1:return {}
        obj=json.loads(raw)
        if not isinstance(obj,dict):return {}
        if obj.get('evt')=='ERROR':
            raise RuntimeError('Discord rechazó la actividad. Verifica el Application ID y el cliente')
        return obj
    def wait(self,nonce):
        until=time.monotonic()+4
        while time.monotonic()<until:
            obj=self.receive()
            if (nonce is None and obj.get('evt')=='READY') or (nonce and obj.get('nonce')==nonce):return
        raise TimeoutError('Discord no respondió')
    def command(self,activity):
        nonce=uuid.uuid4().hex
        self.sock.sendall(packet(1,{'cmd':'SET_ACTIVITY','args':{'pid':os.getpid(),'activity':activity},'nonce':nonce}))
        return nonce
    def publish(self,name,since):
        # El título queda también en los detalles si el cliente conserva el nombre de la aplicación.
        details=name if len(name)>1 else name+' · Steam'
        data={'type':0,'name':details,'details':details,'status_display_type':2,'timestamps':{'start':since}}
        try:self.wait(self.command(data))
        except RuntimeError:
            data.pop('name')
            try:self.wait(self.command(data))
            except RuntimeError:
                data.pop('status_display_type')
                self.wait(self.command(data))
    def pump(self):
        for _ in range(8):
            if not select.select([self.sock],[],[],0)[0]:break
            self.receive()
    def close(self):
        try:self.command(None)
        except OSError:pass
        finally:self.sock.close()

def connect(choices,app):
    for dest in choices:
        try:return Rpc(dest,app)
        except (ConnectionRefusedError,FileNotFoundError):continue
    raise ConnectionRefusedError('Abre Discord de escritorio')

def start_time(boot_seconds):
    elapsed=max(0,int(time.clock_gettime(time.CLOCK_BOOTTIME)-boot_seconds))
    return int(time.time())-elapsed

def service():
    stop=False
    def done(*_):
        nonlocal stop
        stop=True
    signal.signal(signal.SIGTERM,done)
    signal.signal(signal.SIGINT,done)
    info=cfg()
    require(re.fullmatch('[0-9]{17,20}',info['app']),'Configura el Application ID con --instalar.')
    index=Index()
    current=None
    rpc=None
    changed=0
    previous=''
    previous_external=''
    external_start=0
    try:
        while not stop:
            try:
                if rpc:rpc.pump()
                choices=list(endpoints())
                if choices:
                    games,sober=detect(index)
                    if not games and not sober and info.get("heroic"):
                        label=heroic_game(index)
                        if label:
                            game_id="externo-"+label
                            index.names[game_id]=label
                            if previous_external!=label:external_start=time.monotonic()
                            previous_external=label
                            games={game_id:external_start}
                        else:previous_external=""
                    game,msg=eligible(games,sober,info['exclude'],connections(),rpc is not None)
                else:
                    game,msg=None,'Esperando Discord de escritorio'
                ident=(game,games[game]) if game else None
                if ident!=current:
                    if rpc:rpc.close();rpc=None
                    current=ident
                    changed=time.monotonic()
                if game:
                    if rpc is None and time.monotonic()-changed>=WAIT:
                        rpc=connect(choices,info['app'])
                        if connections() not in (0,1):
                            rpc.close();rpc=None
                            msg='Se da prioridad a otra aplicación con RPC'
                        else:rpc.publish(index.names[game],start_time(games[game]))
                    if rpc:msg='Discord confirmó la actividad · '+index.names[game]
                    elif not msg:msg='Esperando por si el juego publica su propia actividad'
            except (RuntimeError,OSError,ValueError,struct.error) as exc:
                if rpc:rpc.close();rpc=None
                changed=time.monotonic()
                msg=('Reintentando · '+str(exc)) if isinstance(exc,(RuntimeError,ConnectionError)) else 'Error de conexión local. Se reintentará'
            if msg!=previous:
                write(STATE,msg+'\n')
                previous=msg
            time.sleep(POLL)
    finally:
        if rpc:rpc.close()
        STATE.unlink(missing_ok=True)

def ctl(*args,required=True):
    proc=subprocess.run(['systemctl','--user',*args],text=True,capture_output=True,timeout=25)
    if required:require(proc.returncode==0,proc.stderr.strip() or 'No fue posible ejecutar systemctl --user')
    return proc.stdout.strip()

def status():
    active=ctl('is-active',NAME,required=False)=='active'
    print('Servicio ·', 'activo' if active else 'inactivo')
    if active:print('Estado ·',read(STATE).strip() or 'iniciando')
    print('Discord ·','socket local encontrado' if list(endpoints()) else 'abre el cliente de escritorio')
    index=Index()
    games,sober=detect(index)
    print('Bibliotecas de Steam ·',len(libraries()),'| Títulos en los manifiestos ·',len(index.names))
    for g in games:print('En ejecución ·',index.names[g],'· AppID',g)
    if sober:print('Sober abierto · se respeta su integración')
    if not games:print('Sin juego identificado. Comprueba de nuevo dentro de una partida de Steam.')
    if cfg()['exclude']:print('Exclusiones ·',', '.join(cfg()['exclude']))

def check_owned():
    for p in (UNIT,DAEMON):
        require(not p.is_symlink() and (not p.exists() or MARK in read(p)[:160]),'Se conserva el archivo existente '+str(p))

def install():
    check_owned()
    info=cfg()
    print('Usa el Application ID público de tu propia aplicación. Nunca pegues un token.')
    app=input('Application ID de Discord'+(' (Enter para conservar el actual)' if info['app'] else '')+' > ').strip() or info['app']
    require(re.fullmatch('[0-9]{17,20}',app),'Se necesita el Application ID numérico.')
    info['app']=app
    info['heroic']=input('¿Compartir también el título de juegos detectados de Heroic y Silver Palace en Discord? [s/N] ').strip().lower() in ('s','sí','si')
    prior={p:read(p) if p.exists() else None for p in (DAEMON,UNIT,SETTINGS)}
    was=ctl('is-active',NAME,required=False)=='active'
    enabled=ctl('is-enabled',NAME,required=False)=='enabled'
    try:
        write(DAEMON,Path(__file__).read_text(encoding='utf-8'))
        write(UNIT,BODY)
        write(SETTINGS,json.dumps(info,indent=2)+'\n')
        ctl('daemon-reload')
        ctl('enable',NAME)
        ctl('restart',NAME)
        time.sleep(.75)
        require(ctl('is-active',NAME)=='active','Falló el inicio del servicio.')
    except BaseException:
        ctl('stop',NAME,required=False)
        if not enabled:ctl('disable',NAME,required=False)
        for p,value in prior.items():
            if value is None:p.unlink(missing_ok=True)
            else:write(p,value)
        ctl('daemon-reload',required=False)
        if was:ctl('start',NAME,required=False)
        raise
    print('Inicio automático habilitado para tu usuario.')
    status()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group()
    for opt in ['instalar','estado','quitar','servicio']:g.add_argument('--'+opt,action='store_true',help=argparse.SUPPRESS if opt=='servicio' else None)
    for opt in ['excluir','incluir']:g.add_argument('--'+opt,metavar='APPID')
    a=p.parse_args()
    require(UID!=0,'Ejecuta sin sudo en tu sesión de Fedora.')
    if a.servicio:return service()
    if a.instalar:return install()
    if a.quitar:
        check_owned()
        if UNIT.exists():
            ctl('disable','--now',NAME)
            UNIT.unlink()
            ctl('daemon-reload')
        DAEMON.unlink(missing_ok=True)
        STATE.unlink(missing_ok=True)
        print('Servicio retirado. Se conservan tu ID público y tus exclusiones en',SETTINGS)
        return
    if a.excluir or a.incluir:
        game=a.excluir or a.incluir
        require(re.fullmatch('[1-9][0-9]{0,9}',game),'Indica un AppID numérico de Steam.')
        info=cfg()
        ids=set(info['exclude'])
        if a.excluir:ids.add(game)
        else:ids.discard(game)
        info['exclude']=sorted(ids)
        write(SETTINGS,json.dumps(info,indent=2)+'\n')
        if UNIT.exists():ctl('try-restart',NAME)
        print('Exclusiones del servicio ·',', '.join(info['exclude']) or 'ninguna')
        return
    status()

if __name__=='__main__':
    try:main()
    except (RuntimeError,OSError,ValueError,subprocess.SubprocessError,KeyboardInterrupt,EOFError) as err:
        sys.exit('Aviso · '+(str(err) or 'Interrumpido'))
