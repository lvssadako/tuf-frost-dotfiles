#!/usr/bin/env python3
"""TUF Frost 1.4 · fondo para HDMI-A-1 con QuickShell. Ejecutar en Kitty sin sudo.
--instalar usa la imagen que guarda Lucid. --imagen RUTA fija otra imagen en la TV.
--estado revisa las capas de Hyprland. --quitar retira solo esta integración.
No modifica ni recarga hyprland.lua. El inicio automático usa systemd del usuario.
Se conserva el encuadre de la versión 1.2 sin quitar las franjas del fondo. No se modifican los originales.
"""
import argparse, fcntl, json, os, re, shutil, signal, subprocess as sp, sys, tempfile, time
from pathlib import Path

home=Path.home()
conf=Path(os.getenv('XDG_CONFIG_HOME') or home/'.config')/'hypr/hyprland.lua'
root=home/'.local/share/tuf-frost/fondo-tv'
shell=root/'shell.qml'
helper=root/'inicio.py'
runtime=Path(os.getenv('XDG_RUNTIME_DIR') or '/run/user/'+str(os.getuid()))
pidfile=runtime/'tuf-fondo-tv.pid'
log=runtime/'tuf-fondo-tv.log'
wall=home/'.cache/current_wallpaper'
live=home/'.cache/current_live_wallpaper'
tv='HDMI-A-1'
ns='tuf-fondo-hdmi'
service='tuf-fondo-hdmi.service'
unit=conf.parent.parent/'systemd/user'/service
body="""# TUF Frost | Fondo TV v1.1
[Unit]
Description=Fondo de la TV de TUF Frost para Hyprland
PartOf=graphical-session.target
ConditionEnvironment=HYPRLAND_INSTANCE_SIGNATURE
ConditionEnvironment=WAYLAND_DISPLAY

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/bin/python3 "%h/.local/share/tuf-frost/fondo-tv/inicio.py" --inicio
TimeoutStartSec=35

[Install]
WantedBy=hyprland-session.target graphical-session.target
"""
extensions={'.jpg','.jpeg','.png','.webp','.bmp'}
template=r'''// TUF Frost | Fondo TV v1.4
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

ShellRoot {
    id: root
    readonly property var initial: (@INITIAL@)
    Variants {
        model: Quickshell.screens.filter(s => s.name === "HDMI-A-1")
        delegate: PanelWindow {
            id: frame
            required property var modelData
            screen: modelData
            WlrLayershell.namespace: "tuf-fondo-hdmi"
            WlrLayershell.layer: WlrLayer.Bottom
            exclusionMode: ExclusionMode.Ignore
            anchors { top: true; bottom: true; left: true; right: true }
            mask: Region {}
            color: "#11263c"
            property var scene: root.initial
            property bool received: false
            property bool moviePlaying: player.item ? player.item.playingNow : false

            function updateScene(data) {
                if (!data.trim()) return
                const next = JSON.parse(data)
                if (next.image === scene.image && next.revision !== scene.revision)
                    picture.source = ""
                scene = next
                received = true
                if (picture.source.toString() !== scene.image)
                    picture.source = scene.image
                check.restart()
            }
            Process {
                id: observer
                command: ["/usr/bin/python3", "-u", @HELPER@, "--seguir"]
                running: true
                stdout: SplitParser { onRead: data => frame.updateScene(data) }
                onExited: retry.restart()
            }
            Timer {
                id: retry
                interval: 3000
                onTriggered: if (!observer.running) observer.running = true
            }
            Timer {
                id: check
                interval: 600
                running: true
                onTriggered: console.info(frame.report())
            }
            function report() {
                let state = !received ? "WAIT" : moviePlaying ? "VIDEO" :
                    picture.status === Image.Ready ? "READY" :
                    picture.status === Image.Loading ? "LOADING" :
                    picture.status === Image.Error ? "ERROR" : "EMPTY"
                return "TUF_TV|" + JSON.stringify({
                    status: state, source: moviePlaying ? scene.video : picture.source.toString(),
                    zoom: moviePlaying ? 1 : picture.scale, tracking: observer.running && received,
                    pinned: scene.pinned, origin: scene.origin, video: scene.video,
                    width: picture.width, height: picture.height
                })
            }
            IpcHandler {
                target: "tufFondoTv"
                function estado(): string { return frame.report() }
            }
            Item {
                anchors.fill: parent
                clip: true
                Image {
                    id: picture
                    anchors.fill: parent
                    fillMode: Image.PreserveAspectCrop
                    asynchronous: true
                    cache: false
                    smooth: true
                    autoTransform: true
                    source: root.initial.image
                    // Mantener el ajuste de la versión 1.2 sin ampliar las bandas del diseño.
                    scale: 1
                    onStatusChanged: check.restart()
                }
                Loader {
                    id: player
                    anchors.fill: parent
                    active: frame.scene.video !== ""
                    source: "FondoVideo.qml"
                    onLoaded: item.movieUrl = Qt.binding(function() { return frame.scene.video })
                }
            }
        }
    }
}
'''
video_qml=r'''// TUF Frost | Fondo TV v1.4
import QtQuick
import QtMultimedia
Item {
    id: viewport
    property string movieUrl: ""
    readonly property bool playingNow: movie.playbackState === MediaPlayer.PlayingState && movie.position > 0 && movie.error === MediaPlayer.NoError
    VideoOutput {
        id: screenVideo
        anchors.fill: parent
        fillMode: VideoOutput.PreserveAspectCrop
        visible: viewport.playingNow
    }
    MediaPlayer {
        id: movie
        videoOutput: screenVideo
        loops: MediaPlayer.Infinite
        source: viewport.movieUrl
        onSourceChanged: if (viewport.movieUrl) play()
        onErrorOccurred: console.warn("Fondo de video: " + errorString)
    }
}
'''

def require(ok,reason):
    if not ok:
        raise RuntimeError(reason)

def read(path):
    return path.read_text(encoding='utf8') if path.is_file() else ''

def save(path,data,mode=0o600):
    require(not path.is_symlink(),'Se conserva el enlace '+str(path))
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        stage=Path(tmp)/'f'
        stage.write_text(data,encoding='utf8')
        stage.chmod(mode)
        os.replace(stage,path)

def hypr(*args):
    p=sp.run(['hyprctl',*args],capture_output=True,text=True,timeout=10)
    require(p.returncode==0,p.stderr.strip() or p.stdout.strip() or 'No responde Hyprland.')
    return p.stdout.strip()

def get(*args):
    return json.loads(hypr('-j',*args))

def active():
    return any(m.get('name')==tv and not m.get('disabled') and m.get('mirrorOf') in ('none','',None)
               for m in get('monitors','all'))

def layer():
    def has(x):
        if isinstance(x,list):
            return any(has(y) for y in x)
        if isinstance(x,dict):
            return x.get('namespace')==ns or any(has(y) for y in x.values())
        return False
    layers=get('layers')
    if isinstance(layers,dict):
        return has(layers.get(tv,{}))
    return has([m for m in layers if isinstance(m,dict) and m.get('name')==tv])

def valid(path):
    return path.is_absolute() and path.suffix.lower() in extensions and path.is_file() and path.stat().st_size>0

videos={'.mp4','.mkv','.mov','.m4v','.webm'}

def stamp(path):
    if path:
        try:
            st=path.stat()
            return st.st_ino,st.st_mtime_ns,st.st_size
        except OSError:
            pass
    return (0,0,0)

def small(p):
    try:
        if p.is_file() and p.stat().st_size<=262144:
            return read(p)
    except (OSError,UnicodeError):
        pass
    return ''

def props(path):
    try:
        obj=json.loads(small(path))
        if isinstance(obj,dict):return obj
    except ValueError:
        pass
    return {}

def local(value,ext=extensions):
    from urllib.parse import unquote
    if not isinstance(value,str):return None
    v=value.strip()
    if v.startswith('file:///'):v=unquote(v[7:])
    if not v or '\0' in v:return None
    p=Path(v)
    if v.startswith('~/'):p=home/v[2:]
    try:
        if p.is_absolute() and p.suffix.lower() in ext and p.is_file() and p.stat().st_size>0:return p
    except OSError:
        pass
    return None

def sources():
    return (wall,live,conf.parent/'fondo.txt',conf.parent.parent/'quickshell/luciddocks/wallpaper.json',
            conf.parent.parent/'quickshell/lucidprefs/prefs.json',runtime/'lucid-gamemode')

def choose(pin=None):
    if pin:return pin,None,'manual'
    w,l,txt,pick,prefs,game=sources()
    lines=small(l).splitlines()+['','']
    base=local(small(w))
    poster=local(lines[1]) or local(lines[0])
    movie=local(lines[0],videos)
    selected=local(props(pick).get('current'))
    # Preferir los archivos aplicados por Lucid a una selección pendiente.
    options=[(w,base),(l,poster),(txt,local(small(txt)))]
    valid_options=[(p,img) for p,img in options if img]
    origin,pic=max(valid_options,key=lambda x:stamp(x[0])[1],default=(pick,selected))
    if selected and stamp(pick)[1]>stamp(origin)[1]:
        pic,origin=selected,pick
    if movie and (origin==l or pic==poster or stamp(l)[1]>=stamp(origin)[1]):
        if props(prefs).get('liveWallpapers',True) and not game.exists():
            return poster or pic,movie,l.name
    return pic,None,origin.name

def current():
    return choose()[0]

def describe(pic,movie,origin,pinned=False):
    return dict(image=pic.as_uri() if pic else '',video=movie.as_uri() if movie else '',
                origin=origin,pinned=pinned,revision=str(stamp(pic)))

def follow():
    pin=local(small(root/'imagen.txt'))
    watched=(root/'imagen.txt',) if pin else sources()
    last=sent=None
    media=()
    while True:
        now=tuple(map(stamp,watched+media))
        if now!=last:
            if last is not None:time.sleep(.18)
            before=tuple(map(stamp,watched))
            pic,movie,origin=choose(pin)
            media=(pic,movie)
            last=before+tuple(map(stamp,media))
            key=(media,stamp(pic),stamp(movie),origin)
            if key!=sent and (pic or movie):
                packet=describe(pic,movie,origin,bool(pin))
                if last!=tuple(map(stamp,watched+media)):continue
                print(json.dumps(packet,ensure_ascii=True),flush=True)
                sent=key
        time.sleep(.8)

def qml(pin=None):
    pic,movie,origin=choose(pin)
    require(pic or movie,'Primero selecciona un fondo con Win + B en Lucid.')
    print('Fondo inicial ·',movie or pic)
    values={'@INITIAL@':describe(pic,movie,origin,bool(pin)),'@HELPER@':str(helper)}
    return re.sub('@[A-Z]+@',lambda m:json.dumps(values[m.group()]),template)

def owned():
    try:
        pid=int(read(pidfile).strip())
        if pid<2: return None
        proc=Path('/proc')/str(pid)
        if proc.stat().st_uid!=os.getuid(): return None
        args=(proc/'cmdline').read_bytes().split(b'\0')
        marked=(os.fsencode(shell) in args or args[-9:-5]==[b'-o',b'HDMI-A-1',b'-c',b'#183753'])
        if marked and b'TUF_FONDO_TV=1' in (proc/'environ').read_bytes().split(b'\0'):
            return pid
    except (OSError,ValueError):
        pass
    return None

def stop():
    old=owned()
    if not old: return
    try:
        fd=os.pidfd_open(old)
        try:
            if owned()==old: signal.pidfd_send_signal(fd,signal.SIGTERM)
        finally:
            os.close(fd)
    except ProcessLookupError:
        return
    for _ in range(40):
        if not owned():return
        time.sleep(.05)
    require(not owned(),'La instancia previa del fondo aún no se cerró.')

def quickshell():
    if owned():return
    exe=shutil.which('quickshell') or shutil.which('qs')
    require(exe,'No se encontró QuickShell. Instálalo con sudo dnf install quickshell.')
    require(shell.is_file(),'No se encontró la configuración del fondo.')
    with os.fdopen(os.open(log,os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_NOFOLLOW,0o600),'w') as out:
        child=sp.Popen([exe,'-p',str(shell)],start_new_session=True,stdin=sp.DEVNULL,stdout=out,
                       stderr=sp.STDOUT,env=dict(os.environ,TUF_FONDO_TV='1'))
    try:
        save(pidfile,str(child.pid))
        for i in range(50):
            time.sleep(.16)
            require(child.poll() is None,'QuickShell se cerró. Revisa '+str(log))
            if not active() or layer():
                return
        raise RuntimeError('No se encontró la capa en HDMI-A-1. Revisa '+str(log))
    except BaseException:
        if child.poll() is None:
            child.terminate()
            child.wait(timeout=3)
        raise

def launch():
    if owned():return
    quickshell()
    time.sleep(.45)
    require(owned(),'QuickShell se cerró. Consulta '+str(log))
    if not active():
        print('En espera de la TV en modo extendido.')
        return
    require(layer(),'No se encontró la capa de la TV.')
    status=report(wait=True)
    require(status not in ('WAIT','ERROR','EMPTY','STOPPED'),'No se pudo confirmar el fondo. Se recuperará la configuración anterior.')


def system(*args):
    p=sp.run(['systemctl','--user',*args],text=True,capture_output=True,timeout=20)
    require(p.returncode==0,p.stderr.strip() or 'No se pudo ejecutar systemctl --user '+args[0])
    return p.stdout.strip()

def enable():
    require(not unit.is_symlink() and (not unit.exists() or read(unit)==body),
            'Se conserva el servicio que ya existe · '+str(unit))
    if not unit.exists():
        save(unit,body,0o644)
    system('daemon-reload')
    system('enable',service)
    require(system('is-enabled',service)=='enabled','No se detectó el inicio automático.')
    print('Inicio automático habilitado para sesiones Hyprland con systemd del usuario.')

def errors():
    try:
        data=get('configerrors')
        values=data if isinstance(data,list) else [data]
        messages=[str(v).strip() for v in values if v and str(v).strip()]
        if messages:
            print('Hyprland · avisos en la configuración, independientes del fondo')
            for row in messages[:5]:
                print(row[:360])
        else:
            print('Hyprland · sin mensajes de error de configuración.')
    except (OSError,ValueError,RuntimeError,sp.SubprocessError):
        print('Consulta los avisos por separado con hyprctl configerrors.')

def picture_state():
    exe=shutil.which('quickshell') or shutil.which('qs')
    if not exe or not owned():return {}
    try:
        reply=sp.run([exe,'-p',str(shell),'ipc','call','tufFondoTv','estado'],
                     capture_output=True,text=True,timeout=2)
        if not reply.returncode:
            for line in reversed(reply.stdout.splitlines()):
                if 'TUF_TV|' in line:
                    data=line.partition('TUF_TV|')[2]
                    if data.startswith('{'):
                        value=json.JSONDecoder().raw_decode(data)[0]
                        if isinstance(value,dict):return value
    except (OSError,sp.SubprocessError,ValueError):
        pass
    return {}

def report(wait=False):
    from urllib.parse import unquote
    if not active():
        print('TV desconectada o fuera del modo extendido.')
        return 'INACTIVE'
    if not layer():
        print('Sin capa de QuickShell en HDMI-A-1.')
        return 'UNKNOWN'
    end=time.monotonic()+(8 if wait else 0)
    while True:
        data=picture_state()
        state=data.get('status','UNKNOWN')
        if state not in ('WAIT','LOADING','EMPTY','UNKNOWN','ERROR') and not (
                data.get('video') and state=='READY' and end-time.monotonic()>6):break
        if time.monotonic()>=end or (state=='UNKNOWN' and end-time.monotonic()<6):break
        time.sleep(.22)
    if not data:
        print('Capa activa. QuickShell no confirmó el estado por IPC. Revisa --estado.')
        return state
    if state=='WAIT':
        print('Esperando al asistente de sincronización.')
        return state
    if not data.get('tracking'):
        print('El seguimiento se detuvo. QuickShell reintentará iniciarlo.')
        return 'STOPPED'
    print('Imagen fija manual' if data.get('pinned') else 'Sincronización con Lucid activa · '+str(data.get('origin')))
    if state in ('READY','VIDEO'):
        print('Video en reproducción' if state=='VIDEO' else 'Imagen cargada','·',unquote(data['source'].split('/')[-1]))
        print('HDMI-A-1 · pantalla completa · zoom adicional %.1f %%'%((data['zoom']-1)*100))
        if data.get('video') and state!='VIDEO':print('Se muestra la imagen de respaldo del video.')
    else: print('Estado de carga ·',state)
    return state


def configure(remove,pin):
    if remove:
        if os.path.lexists(unit):
            require(not unit.is_symlink() and read(unit)==body,'El servicio cambió. Se conserva sin modificar.')
            system('disable','--now',service)
            unit.unlink()
            system('daemon-reload')
        stop()
        print('Se detuvo el fondo de la TV y se retiró su inicio automático.')
        return
    errors()
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    rendered=qml(pin)
    clip=root/'FondoVideo.qml'
    before={path:read(path) if path.exists() else None for path in (shell,helper,root/'imagen.txt',clip)}
    for path,txt in before.items():
        require(not path.is_symlink() and (path.name=='imagen.txt' or txt is None or 'TUF Frost | Fondo TV v1' in txt),'Ruta ocupada · '+str(path))
    was=owned()
    stop()
    try:
        save(helper,Path(__file__).read_text(),0o700)
        save(root/'imagen.txt',str(pin) if pin else '')
        save(clip,video_qml)
        save(shell,rendered)
        launch()
    except BaseException:
        stop()
        for path,txt in before.items():
            if txt is not None:
                save(path,txt,0o700 if path==helper else 0o600)
            else:
                path.unlink(missing_ok=True)
        if was and before[shell] is not None:quickshell()
        raise
    try:
        enable()
    except (OSError,RuntimeError,sp.SubprocessError) as e:
        print('El fondo está activo en esta sesión, pero no se pudo confirmar el inicio automático ·',e)
    print('Comprueba la imagen en la TV. No se editó ni se recargó hyprland.lua.')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group()
    g.add_argument('--instalar',action='store_true',help='Seguir la imagen de Lucid en la TV')
    g.add_argument('--imagen',type=Path,metavar='RUTA',help='Usar una imagen distinta en la TV')
    g.add_argument('--estado',action='store_true',help='Comprobar la pantalla y la capa')
    g.add_argument('--quitar',action='store_true',help='Retirar la capa y el inicio automático')
    g.add_argument('--inicio',action='store_true',help=argparse.SUPPRESS)
    g.add_argument('--seguir',action='store_true',help=argparse.SUPPRESS)
    args=p.parse_args()
    require(os.geteuid()!=0 and os.getenv('WAYLAND_DISPLAY') and os.getenv('HYPRLAND_INSTANCE_SIGNATURE'),
            'Ejecuta sin sudo en una terminal dentro de Hyprland.')
    if args.seguir:return follow()
    with (runtime/'tuf-fondo-tv.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if args.inicio:
            if unit.is_file() and read(unit)==body:
                launch()
        elif args.instalar or args.imagen or args.quitar:
            pin=args.imagen.expanduser().resolve() if args.imagen else None
            require(pin is None or valid(pin),'Indica un archivo JPG, PNG, WebP o BMP válido.')
            configure(args.quitar,pin)
        else:
            errors()
            print('HDMI extendido ·',active(),'| Capa registrada en Hyprland ·',layer())
            print('Fuente actual ·',read(root/'imagen.txt') or current() or 'sin imagen estática')
            report()
            print('Proceso ·',owned() or 'inactivo','| Registro ·',log)
            if log.is_file() and not owned():
                print('\n'.join(log.read_text(errors='replace').splitlines()[-10:]))
if __name__=='__main__':
    try:main()
    except (RuntimeError,ValueError,OSError,sp.SubprocessError,KeyboardInterrupt) as e:
        sys.exit('ALTO · '+(str(e) or 'Interrumpido'))
