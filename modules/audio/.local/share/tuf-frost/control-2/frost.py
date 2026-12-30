#!/usr/bin/env python3
"""TUF Frost Control Center 2.0 · procesos de la sesión."""
import copy, fcntl, json, os, re, signal, shutil, subprocess as sp, sys, time, uuid
from pathlib import Path
import audio, discord

HOME=Path.home()
HERE=Path(__file__).resolve().parent
RUN=Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}")/"tuf-cc2"
BASE=audio.STATE.parent/"control-2"
CFG=audio.CFG/"tuf-frost/centro.json"
STATE=RUN/"estado.json"
LOG=BASE/"avisos.log"
RECORD=BASE/"sesion.json"
DEFAULT=dict(mode="auto",gaming=True,films=False,apps=False,hz=False,cadence=False,
             island=True,remember=False,profile={},volume={},quiet=False)
LABELS=dict(auto="Automático",game="Juego",local="Streaming · laptop",tv="Streaming · HDMI",
            here="Streaming · salida actual",off="Manual",normal="Escritorio",music="Música")
PWR={"power-saver":"Silencioso","balanced":"Equilibrado","performance":"Rendimiento"}
SCREEN="eDP-1"
TV="HDMI-A-1"
def raw(p):
    try:return Path(p).read_text().strip()
    except OSError:return ""
def read(p,d=None):
    try:return json.loads(raw(p))
    except ValueError:return copy.deepcopy(d)
def save(p,d):
    b=(json.dumps(d,ensure_ascii=False,sort_keys=True)+"\n").encode()
    if not p.is_file() or p.read_bytes()!=b:audio.write(p,b)
def note(s):
    BASE.mkdir(parents=True,exist_ok=True)
    if LOG.is_file() and LOG.stat().st_size>131072:LOG.replace(LOG.with_suffix(".prev"))
    with LOG.open("a") as f:print(time.strftime("%F %T"),str(s)[:200],file=f)
def cmd(*a,hard=False,timeout=3):
    try:
        x=sp.run(a,capture_output=True,timeout=timeout,text=True,errors="replace",
                 env={**os.environ,"LC_ALL":"C"})
        if not x.returncode:return x.stdout.strip()
        if hard:raise RuntimeError((x.stderr or x.stdout or "Error de "+a[0]).strip()[:120])
    except (OSError,sp.TimeoutExpired):
        if hard:raise RuntimeError("No responde "+a[0])
    return ""
def js(*a,default=None):
    try:return json.loads(cmd(*a))
    except ValueError:return default
def profiles():
    audio.NAMES.update(speech="TUF Frost - Streaming Laptop",phones="TUF Frost - Auriculares")
    audio.LABELS.update(speech="Series · laptop",phones="Auriculares")
    for key,gains in [("speech",[-5,-1,-1.8,-.5,1.2,1.9,.4,-.6]),("phones",[-.5,.3,-.5,0,.5,.8,0,-.4])]:
        p=copy.deepcopy(audio.PACK["film"] if key=="speech" else audio.PACK["music"])
        o=p["output"]
        o["blocklist"]=[x for x in o["blocklist"] if x.lower() not in ("mpv","vlc","vlc media player")]
        eq=o["equalizer#0"]
        eq["input-gain"]=-3.2
        for ch in ["left","right"]:
            for i,g in enumerate(gains):eq[ch]["band"+str(i)]["gain"]=g
        if key=="speech":o["compressor#0"].update(threshold=-20.0,ratio=1.8,attack=15.0,release=210.0)
        audio.PACK[key]=p
profiles()

# El controlador de salida comparte proceso con la entrada de voz.
VOICE={"clean":"TUF Frost - Voz A16","direct":"TUF Frost - Mic directo"}
def voice_enabled():
    return (CFG.parent/"voz-a16.activa").is_file()
def start_voice():
    if not voice_enabled():return
    audio.STATE.mkdir(parents=True,exist_ok=True)
    audio.wake()  # El estado de entrada se conserva en la base de EasyEffects.
def voice_status():
    if not voice_enabled():return ""
    if not audio.SOCK.exists():return "offline"
    if audio.exchange("get_global_bypass")=="1":return "bypass"
    name=audio.exchange("get_last_loaded_preset:input")
    return next((k for k,v in VOICE.items() if name==v),"custom")
def apply_voice(key):
    if key not in VOICE or not voice_enabled():raise RuntimeError("Perfil de micrófono no disponible")
    name=VOICE[key]
    if not (audio.PRESETS.parent/"input"/(name+".json")).is_file():
        raise RuntimeError("Falta el perfil de entrada "+name)
    if key=="clean":
        src=cmd("pactl","get-default-source",hard=True)
        dev=next((x for x in js("pactl","-f","json","list","sources",default=[]) if x["name"]==src),{})
        if dev.get("active_port")!="analog-input-internal-mic":
            raise RuntimeError("Voz A16 está diseñado para el micrófono interno. Selecciónalo en Entrada.")
    start_voice()
    if audio.exchange("get_global_bypass")=="1":
        raise RuntimeError("Desactiva la omisión global en EasyEffects para usar los perfiles de voz.")
    audio.exchange("load_preset:input:"+name,False)
    for _ in range(25):
        time.sleep(.1)
        if audio.exchange("get_last_loaded_preset:input")==name:return
    raise RuntimeError("EasyEffects no confirmó el perfil de micrófono")
def ee_status():
    if not audio.SOCK.exists():return None
    return audio.online()
def apply_ee(name):
    if not name or "\n" in name or len(name)>100:raise RuntimeError("Nombre de perfil no válido")
    if not audio.SOCK.exists():audio.STATE.mkdir(parents=True,exist_ok=True)
    audio.wake()
    audio.exchange("load_preset:output:"+name,False)
    for _ in range(25):
        time.sleep(.1)
        if audio.current()==name:return
    raise RuntimeError("EasyEffects no confirmó el perfil")
def prop(d,k):return str(d.get("properties",{}).get(k,""))
def volume(d):
    v=list(d.get("volume",{}).values())
    return round(sum(x.get("value",0) for x in v)*100/(max(1,len(v))*65536))
def streams():
    result=[]
    for d in js("pactl","-f","json","list","sink-inputs",default=[]):
        title=prop(d,"application.name") or prop(d,"application.process.binary") or prop(d,"media.name")
        if not title or re.search(r'easyeffects|easy effects|pulse[a-z]*audio|loopback',title,re.I):continue
        if prop(d,"media.role") in ["event","filter"]:continue
        result.append(dict(name=title[:52],id=d["index"],vol=volume(d),sink=str(d.get("sink")),serial=prop(d,"object.serial") or str(d["index"])))
    return result
def sinks():
    default=cmd("pactl","get-default-sink")
    out=[]
    for d in js("pactl","-f","json","list","sinks",default=[]):
        n=d["name"];port=d.get("active_port") or ""
        if isinstance(port,dict):port=port.get("name","")
        if not n.startswith(("alsa_output","bluez_output")):continue
        kind="tv" if "hdmi" in n+port else "phones" if "headphone" in port or n.startswith("bluez") else "local" if "analog" in n or "speaker" in port else "usb"
        if n.startswith("alsa_output.usb-") and kind=="local":kind="usb"
        out.append(dict(name=n,port=port,kind=kind,vol=volume(d),id=str(d["index"]),muted=d.get("mute"),
            title=dict(local="Bocinas",phones="Audífonos",tv="HDMI",usb="USB")[kind],active=n==default,
            key=n+"|"+port,live=d.get("state")=="RUNNING"))
    return out
def route(target,allout):
    if target=="local":
        return next((x for x in allout if x["kind"]=="local" and x["name"].startswith("alsa_output.pci-")),None)
    if target=="tv":
        return next((x for x in allout if x["kind"]=="tv" and "01_00.1" in x["name"]),None)
    return next((x for x in allout if x["active"]),None)
def codec():
    for n in js("pw-dump",default=[]):
        info=n.get("info") or {};pr=info.get("props",{})
        if pr.get("media.class")!="Audio/Sink" or "hdmi" not in pr.get("node.name","") or info.get("state")!="running":continue
        for f in (info.get("params",{}).get("Format") or []):
            if str(f.get("mediaSubtype","")).lower()=="iec958":
                k=str(f.get("iec958Codec",f.get("audio.iec958.codec",""))).upper()
                return {"AC3":"Dolby Digital","EAC3":"Dolby Digital Plus","TRUEHD":"Dolby TrueHD"}.get(k,k or "IEC958")
            if f.get("mediaSubtype")=="raw":return "PCM"
    return ""
def ac():
    feeds=[raw(d/"online") for d in Path("/sys/class/power_supply").glob("*/") if raw(d/"type") in ("Mains","USB_PD")]
    if any(v in ("0","1") for v in feeds):return "1" in feeds
    for d in Path("/sys/class/power_supply").glob("*/"):
        if raw(d/"type")=="Battery" and raw(d/"status") in ("Charging","Discharging","Full","Not charging"):
            return raw(d/"status")!="Discharging"
    return None
def charge():
    return next(iter(sorted(Path("/sys/class/power_supply").glob("BAT[0-9]/charge_control_end_threshold"))),None)
def gpu():
    base=Path("/sys/bus/pci/devices/0000:01:00.0")
    if not base.exists():return "GPU no detectada"
    state=raw(base/"power/runtime_status")
    if state!="active":return "En reposo" if state=="suspended" else "Sin lectura"
    v=cmd("nvidia-smi","-i","0000:01:00.0","--query-gpu=utilization.gpu,temperature.gpu,power.draw","--format=csv,noheader,nounits",timeout=2).split(", ")
    if len(v)!=3:return "Activa"
    return f"{v[0]} %   {v[1]} °C   "+(v[2]+" W" if v[2][0:1].isdigit() else "")
def ppd():
    for service in ("org.freedesktop.UPower.PowerProfiles","net.hadess.PowerProfiles"):
        address=[service,"/"+service.replace(".","/"),service,"ActiveProfile"]
        val=cmd("busctl","--system","get-property",*address)
        if val.startswith('s "') and val[3:-1] in PWR:return address,val[3:-1]
    return [],""
def power():
    return cmd("powerprofilesctl","get") or ppd()[1]
def power_set(v):
    if v not in PWR:raise RuntimeError("Perfil no válido")
    if shutil.which("powerprofilesctl"):cmd("powerprofilesctl","set",v,hard=True)
    else:
        addr,_=ppd()
        if not addr:raise RuntimeError("No responde el servicio de perfiles de Fedora")
        cmd("busctl","--system","set-property",*addr,"s",v,hard=True)
    if power()!=v:raise RuntimeError("Fedora no confirmó el cambio de energía")
def monitor(name):
    return next((m for m in js("hyprctl","-j","monitors",default=[]) if m.get("name")==name),{})
def mode_for(m,fps,exact=False):
    choices=[]
    for entry in m.get("availableModes",[]):
        a=re.fullmatch(r"(\d+)x(\d+)@([\d.]+)Hz",entry)
        if a and (int(a[1]),int(a[2]))==(m["width"],m["height"]):
            val=float(a[3]);n=1 if exact else round(val/fps)
            if n>=1 and abs(val/n-fps)<(.1 if exact else .015):choices.append(val)
    return min(choices,key=lambda r:abs(r-fps)) if exact and choices else max(choices,default=None)
def change_rate(name,rate):
    m=monitor(name)
    if not m or m.get("mirrorOf","none") not in ["none",None,""] or m.get("transform",0)!=0:raise RuntimeError("Pantalla no disponible o transformada")
    r=mode_for(m,rate,True)
    if not r:raise RuntimeError("La pantalla no anuncia ese modo")
    if abs(m["refreshRate"]-r)<.02:return
    if name not in (SCREEN,TV):raise RuntimeError("Monitor desconocido")
    code='hl.monitor({ output = "%s", mode = "%dx%d@%.3f", position = "%dx%d", scale = %.5f })'%(name,m["width"],m["height"],r,m["x"],m["y"],m["scale"])
    if cmd("hyprctl","eval",code,hard=True).lower()!="ok":raise RuntimeError("Hyprland rechazó el modo")
    time.sleep(.45)
    if abs(monitor(name).get("refreshRate",0)-r)>.02:raise RuntimeError("No se confirmó la frecuencia")
def focus_mode():
    w=js("hyprctl","-j","activewindow",default={})
    klass=w.get("class","").lower()
    if klass in ("mpv","vlc","org.videolan.vlc","io.github.celluloid_player.celluloid","haruna","org.kde.haruna"):return "here"
    if w.get("fullscreen") and re.search(r"zen|firefox|chrom|brave|edge",klass) and re.search(r'netflix|disney\+|prime video|crunchyroll|hbo max|apple tv|paramount\+',w.get("title",""),re.I):return "here"
    return "music" if re.search("spotify|spotifast|rhythmbox|audacious",klass) else "normal"
def extra_games():
    for p in Path("/proc").glob("[0-9]*/comm"):
        try:
            if p.stat().st_uid!=os.getuid():continue
            n=raw(p).lower()
            if n.startswith(("silverpalacecli","robloxplayerbet")):return True
            if not n.endswith(".exe") or n in discord.SKIP or any(x in n for x in ("helper","launcher","updater","setup","crash")):continue
            cwd=os.readlink(p.parent/"cwd")
            if re.search(r"/(heroic|legendary|epic games|gog games|silverpalacegamesglobal)(/|$)",cwd,re.I):return True
        except OSError:pass
    for w in js("hyprctl","-j","clients",default=[]):
        k=w.get("class","").lower()
        if k.startswith(("steam_app_","org.vinegarhq.sober")):return True
        if k in ("heroic","com.heroicgameslauncher.hgl"):continue
        if w.get("fullscreen") and k.endswith(".exe") and "launcher" not in k:return True
    return False
def available_codecs(target):
    names={"AC3":"ac3","EAC3":"eac3","TRUEHD":"truehd"}
    for n in js("pw-dump",default=[]):
        info=n.get("info") or {}
        if info.get("props",{}).get("node.name")==target:
            for f in info.get("params",{}).get("Props",[]):
                if isinstance(f.get("iec958Codecs"),list):
                    return [names[str(c).upper()] for c in f["iec958Codecs"] if str(c).upper() in names]
    return []
def video_args(p,d,match):
    if not p.is_file():raise RuntimeError("No encontré el archivo local")
    if not d:raise RuntimeError("Salida sin conectar")
    tv=d["kind"]=="tv"
    name=TV if tv else SCREEN
    m=monitor(name)
    args=["mpv","--no-config","--profile=high-quality","--hwdec=auto","--fullscreen","--no-ytdl","--no-resume-playback"]
    if m:args+=["--fs-screen-name="+name]
    if tv:
        args+=["--audio-device=pipewire/"+d["name"]]
        codecs=available_codecs(d["name"])
        if codecs:args+=["--audio-spdif="+",".join(codecs)]
    else:args+=["--audio-channels=stereo"]
    rate=None
    if match and m:
        f=cmd("ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=avg_frame_rate","-of","csv=p=0",str(p.absolute()),timeout=6)
        if re.fullmatch(r"\d+/\d+",f):
            a,b=map(int,f.split("/"))
            if b and 10<=a/b<=120:rate=mode_for(m,a/b)
    return args+["--",str(p.absolute())],name,rate


def ee_key():
    current=ee_status()
    return next((k for k,v in audio.NAMES.items() if v==current),""),current
def settings():
    return {**copy.deepcopy(DEFAULT),**read(CFG,{})}
def send(what,value=""):
    RUN.mkdir(mode=0o700,parents=True,exist_ok=True)
    if not STATE.exists() or time.time()-STATE.stat().st_mtime>25:raise RuntimeError("El centro no está activo. Vuelve a iniciar Lucid.")
    save(RUN/("cmd-"+str(time.time_ns())+uuid.uuid4().hex+".json"),[what,value])
class Session:
    def __init__(self):
        self.cfg=settings()
        self.index=discord.Index()
        self.old=read(RECORD,{})
        self.mode="normal";self.dest="";self.previous="";self.inhibit=None
        self.return_to=self.cfg["mode"] if self.cfg["mode"] in ("auto","off") else "auto";self.cfg["mode"]=self.return_to
        self.manual=False;self.expires=0;self.error="";self.last_ac=None
        self.film=None;self.filetarget="";self.chooser=None
        self.last_play=0;self.last_game=0;self.last_hz=None
        self.last_probe=0;self.gpu="";self.last_format=""
        self.cached_power=""
    def warn(self,msg):
        self.error=str(msg)[:135];self.expires=time.time()+10;note(msg)
    def tryit(self,fn,*a):
        try:return fn(*a)
        except Exception as e:self.warn(e)
    def keep(self,key,old,value):
        if key in self.old:old=self.old[key][0]
        self.old[key]=[old,value];save(RECORD,self.old)
    def release(self,key,undo=True):
        if key not in self.old:return
        was,own=self.old[key]
        if undo and was!=own:
            if key=="audio" and ee_status()==own:
                if was is None and voice_enabled():
                    # Registro de una sesión previa a la activación de la voz.
                    if (audio.PRESETS/(audio.NAMES["flat"]+".json")).is_file():
                        apply_ee(audio.NAMES["flat"])
                elif was is None:
                    audio.exchange("quit_app",False)
                    for _ in range(12):
                        time.sleep(.08)
                        if ee_status() is None:break
                elif was:apply_ee(was)
            if key=="power" and power()==own:power_set(was)
            if key=="default" and cmd("pactl","get-default-sink")==own:
                if any(x["name"]==was for x in sinks()):cmd("pactl","set-default-sink",was,hard=True)
            if key in (SCREEN,TV):
                m=monitor(key)
                if m and abs(m["refreshRate"]-own)<.02:change_rate(key,was)
        self.old.pop(key,None);save(RECORD,self.old)
    def revert(self,full=False):
        self.sleep_lock(False)
        for k in list(self.old):
            if k==SCREEN and self.cfg["hz"] and not full and k!=self.filetarget:continue
            self.tryit(self.release,k)
    def sleep_lock(self,on):
        if self.inhibit and (not on or self.inhibit.poll()!=None):
            if self.inhibit.poll()==None:
                self.inhibit.stdin.close()
                try:self.inhibit.wait(1)
                except sp.TimeoutExpired:self.inhibit.terminate()
            else:self.warn("No se pudo inhibir la suspensión")
            self.inhibit=None
        if on and not self.inhibit and shutil.which("systemd-inhibit"):
            self.inhibit=sp.Popen(["systemd-inhibit","--what=idle:sleep","--mode=block","--who=TUF Frost",
                "--why=Juego o reproducción en curso","/usr/bin/cat"],stdin=sp.PIPE,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
    def set_audio(self,k,manual=False):
        if k not in audio.NAMES:raise RuntimeError("Perfil desconocido")
        name=audio.NAMES[k]
        if voice_enabled():start_voice()
        was=ee_status()
        if not manual and (was=="" or (was and not (audio.PRESETS/(was+".json")).is_file())):
            raise RuntimeError("Guarda o elige un perfil base de EasyEffects para poder recuperarlo")
        if not (audio.PRESETS/(name+".json")).exists():raise RuntimeError("No se encontró el perfil")
        if manual:self.release("audio",False)
        if was!=name:
            if not manual:self.keep("audio",was,name)
            apply_ee(name)
        if manual:self.manual=True
    def rate(self,n,r):
        m=monitor(n)
        if not m or not mode_for(m,r,True):raise RuntimeError("Frecuencia no disponible")
        if abs(m["refreshRate"]-r)>.02:
            self.keep(n,m["refreshRate"],r)
            change_rate(n,r)
    def decide(self):
        now=time.monotonic()
        if self.film and self.film.poll() is None:return self.filemode
        if self.film:
            if self.film.returncode: self.warn("mpv terminó con un error de reproducción")
            self.tryit(self.release,self.filetarget)
            self.film=None;self.filetarget="";self.last_hz=None
        if self.cfg["mode"]!="auto":return self.cfg["mode"]
        if self.cfg["gaming"]:
            games,sober=discord.detect(self.index)
            if games or sober or discord.heroic_game(self.index) or extra_games():self.last_game=now
            if self.last_game and now-self.last_game<7:return "game"
        if self.cfg["films"] or self.cfg["apps"]:
            active=focus_mode()
            if self.cfg["films"] and active=="here":self.last_play=now
            if self.cfg["films"] and self.last_play and now-self.last_play<12:return "here"
            if self.cfg["apps"] and active=="music":return "music"
        return "normal"
    def perform(self,op,v):
        c=self.cfg
        if op=="mode" and v=="back":v=self.return_to if c["mode"]!="auto" else "off"
        if op=="mode" and v in ("auto","game","tv","local","here","off"):
            if self.film and self.film.poll() is None:raise RuntimeError("Cierra la película para cambiar de modo")
            if v in ("local","tv") and not route(v,sinks()):raise RuntimeError("Salida no disponible. Comprueba la conexión o el puerto de audio.")
            if v in ("auto","off"):self.return_to=v
            c["mode"]=v;self.last_play=0;self.last_game=0;self.previous=""
        elif op=="toggle" and v in ("gaming","apps","films","hz","island","cadence","remember","quiet"):
            c[v]=not c[v]
            if v=="hz":
                self.last_hz=None
                if not c[v] and self.filetarget!=SCREEN:self.tryit(self.release,SCREEN)
            if v=="quiet":self.last_ac="reset"
        elif op=="voice":apply_voice(v)
        elif op=="audio":
            self.set_audio(v,True)
            out=route("",sinks())
            if out and self.mode in ("normal","off"):c["profile"][out["key"]]=v
        elif op=="power":
            power_set(v);self.release("power",False);c["quiet"]=False
        elif op=="volume":
            sid,serial,value=v.split(":");value=int(value)
            item=next((j for j in streams() if str(j["id"])==sid and j["serial"]==serial),None)
            if not item or not 0<=value<=100:raise RuntimeError("La aplicación cambió")
            if item["sink"] in [x["id"] for x in sinks() if x["kind"]=="tv"] and codec() not in ("","PCM"):
                raise RuntimeError("Controla el audio digital en la TV")
            cmd("pactl","set-sink-input-volume",sid,str(value)+"%",hard=True)
        elif op=="file":
            if self.chooser or self.film:raise RuntimeError("Ya hay una sesión de video")
            if v not in ("tv","local","here") or not route(v,sinks()):raise RuntimeError("Selecciona una salida disponible")
            if not shutil.which("mpv"):raise RuntimeError("Falta mpv")
            if shutil.which("kdialog"):args=["kdialog","--getopenfilename",str(HOME),"*.mkv *.mp4 *.webm *.mov *.avi *.m4v *.ts *.mpg"]
            elif shutil.which("zenity"):args=["zenity","--file-selection","--title=Seleccionar película"]
            else:raise RuntimeError("Instala kdialog o zenity")
            self.filemode=v
            self.chooser=sp.Popen(args,stdout=sp.PIPE,text=True)
        elif op=="backup":
            import Centro
            dest=Centro.backup()
            self.warn("Respaldo guardado · "+dest.name)
        elif op=="panel":self.last_probe=time.monotonic()+10
        else:raise RuntimeError("Acción desconocida")
        if op in ("mode","toggle","audio","power"):save(CFG,{**c,"mode":self.return_to})
    def launch(self):
        if not self.chooser or self.chooser.poll() is None:return
        q=self.chooser;self.chooser=None
        path=q.communicate()[0].strip()
        if q.returncode or not path:return
        target=route(self.filemode,sinks())
        args,name,r=video_args(Path(path),target,self.cfg["cadence"])
        self.filetarget=name
        if r:self.tryit(self.rate,name,r)
        if not r and self.cfg["cadence"]:self.warn("Se mantiene la frecuencia actual")
        try:self.film=sp.Popen(args,stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
        except Exception:
            self.tryit(self.release,name);self.filetarget="";self.last_hz=None
            raise
    def update(self):
        c=self.cfg;now=time.monotonic()
        self.tryit(self.launch)
        mode=self.decide()
        out=sinks()
        want=route(mode,out)
        if mode in ("tv","local") and want and self.previous==mode and not want["active"] and route("",out):
            mode="here";c["mode"]=mode
        if mode in ("tv","local") and not want:
            self.warn("Salida desconectada · se libera el modo Streaming")
            c["mode"]="off";save(CFG,{**c,"mode":self.return_to});mode="off";want=route("",out)
            if self.film and self.film.poll() is None:self.film.terminate()
        busy=mode in ("tv","local","here","game")
        changed=mode!=self.previous
        if changed:
            self.tryit(self.release,"audio")
            self.tryit(self.release,"default")
            self.tryit(self.release,"power")
            self.manual=False;self.last_ac=None
            out=sinks();want=route(mode,out)
            if mode in ("tv","local") and want and not want["active"]:
                past=cmd("pactl","get-default-sink")
                if past:
                    self.keep("default",past,want["name"])
                    cmd("pactl","set-default-sink",want["name"],hard=True)
                    out=sinks()
            self.sleep_lock(busy)
        self.mode=mode
        acnow=ac()
        if self.last_ac!=acnow or changed:
            self.last_ac=acnow
            target="power-saver" if c["quiet"] else "performance" if mode=="game" and acnow else ""
            p=power()
            if not target:self.tryit(self.release,"power")
            elif not p:self.warn("Sin servicio de perfiles de energía")
            elif p and p!=target:
                self.keep("power",p,target);self.tryit(power_set,target)
        if c["hz"] and acnow is not None and self.filetarget!=SCREEN and self.last_hz!=acnow:
            self.last_hz=acnow;self.tryit(self.rate,SCREEN,144 if acnow else 60)
        d=route("",out)
        key=d["key"] if d else ""
        if key and key!=self.dest:
            if self.dest and not changed:self.tryit(self.release,"audio")
            self.manual=False
            if c["remember"] and key in c["volume"] and self.dest and not (d["kind"]=="tv" and codec() not in ("","PCM")):
                v=max(0,min(100,int(c["volume"][key])))
                cmd("pactl","set-sink-volume",d["name"],str(v)+"%")
                d["vol"]=v
        if d and c["remember"] and not d["muted"] and c["volume"].get(key)!=d["vol"]:
            if d["kind"]!="tv" or codec() in ("","PCM"):
                c["volume"][key]=min(100,d["vol"]);save(CFG,{**c,"mode":self.return_to})
        if d and (changed or key!=self.dest) and not self.manual:
            preset={"game":"mix","music":"music","local":"speech","tv":"flat","here":{"local":"speech","tv":"flat","phones":"phones"}.get(d["kind"],"film")}.get(mode)
            if mode=="normal" and self.dest and key!=self.dest:preset=c["profile"].get(key)
            if preset:self.tryit(self.set_audio,preset)
        self.dest=key;self.previous=mode
        info=shutil.disk_usage(HOME)
        disk=dict(pct=round(info.used*100/info.total),free=round(info.free/2**30))
        visible=now<self.last_probe
        if visible:
            self.gpu=gpu();self.cached_power=power()
        if visible or changed:self.last_format=codec() if any(x["kind"]=="tv" and x["live"] for x in out) else ""
        k,name=self.tryit(ee_key) or ("","")
        skip=bool(name and self.tryit(audio.exchange,"get_global_bypass")=="1")
        limit=charge()
        result=dict(voice=self.tryit(voice_status) or ("offline" if voice_enabled() else ""),mode=mode,busy=busy,title=LABELS[mode],choice=c["mode"],cfg={k:v for k,v in c.items() if k not in ("profile","volume")},
            profile=k,audio=("Omitido · " if skip else "")+audio.LABELS.get(k,name or "Elegir perfil"),
            destination=d["title"] if d else "Predeterminada",tv=bool(route("tv",out)),local=bool(route("local",out)),
            gpu=self.gpu,disk=disk,watts=raw("/sys/firmware/acpi/platform_profile"),charge=raw(limit) if limit else "",
            connected=acnow,power=self.cached_power,codec=self.last_format,mixer=streams() if visible else [],
            warn=self.error if time.time()<self.expires else "",session=bool(self.film),time=int(time.time()))
        save(STATE,result)
def daemon():
    RUN.mkdir(mode=0o700,parents=True,exist_ok=True)
    lock=(RUN/"lock").open("a")
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:return
    parent=os.getppid();s=Session();done=False
    def end(*_):
        nonlocal done
        done=True
    signal.signal(signal.SIGTERM,end);signal.signal(signal.SIGINT,end)
    s.tryit(start_voice)
    s.revert(True);last=0
    try:
        while not done and os.getppid()==parent:
            dirty=False
            for p in sorted(RUN.glob("cmd-*.json")):
                if time.time()-p.stat().st_mtime<12:
                    try:
                        op,v=read(p);s.perform(op,v);dirty=True
                    except Exception as e:s.warn(e);dirty=True
                p.unlink(missing_ok=True)
            if dirty or time.monotonic()-last>(2.5 if s.last_probe>time.monotonic() else 4):
                try:s.update()
                except Exception as e:s.warn(e)
                last=time.monotonic()
            time.sleep(.36 if s.last_probe>time.monotonic() or s.chooser else .8)
    finally:
        s.revert(True);STATE.unlink(missing_ok=True)
if __name__=="__main__":
    os.umask(0o077)
    if sys.argv[1:]==["daemon"]:daemon()
    elif len(sys.argv)==3:send(*sys.argv[1:])

