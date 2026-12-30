#!/usr/bin/env python3
"""TUF Frost Control Center 2.0 para Fedora con Lucid 1.21.2."""
import argparse, fcntl, hashlib, json, os, re, shutil, subprocess as sp, sys, tempfile, time, zipfile
from pathlib import Path
import audio, frost
from frost import HOME, HERE, BASE, CFG, STATE, raw, read, save, cmd
QS=audio.QS
APP=audio.DATA/"tuf-frost/control-2"
MAN=BASE/"instalacion.json"
CS=BASE/"copias"
PANEL=audio.PANEL
ANIM=audio.CFG/"hypr/modules/animations.lua"
THEME=HOME/".cache/current_theme"
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def before(p):
    need(not p.is_symlink(),"Se conserva el enlace "+str(p))
    need(p.resolve().is_relative_to(HOME.resolve()),"Ruta externa a tu carpeta personal · "+str(p))
    return p.read_bytes() if p.is_file() else None
def replace(s,k,x):
    need(s.count(k)==1,"Lucid difiere de la versión probada · "+k[:60])
    return s.replace(k,x)
def patch_panel(s):
    if audio.MARK in s:
        need(audio.SAVE.is_file() and audio.patch(audio.SAVE.read_text())==s,
             "El panel 1.0 no coincide con su respaldo. Se conserva.")
    else:s=audio.patch(s)
    s=replace(s,audio.MARK,"// TUF_FROST_CC2")
    s=replace(s,'"TufAudio.qml"','"FrostStrip.qml"')
    i=s.index('case "disk":',s.index("function gauge("))
    j=s.index('\n        }',i)
    s=s[:i]+'''case "disk": {
            const disk=FrostState.snapshot.disk
            return {value:disk?disk.pct/100:0,center:disk?String(disk.pct):"—",label:"SSD interno",
                    detail:disk?disk.free+" GiB libres":"Leyendo…",tone:disk&&disk.pct>100-Prefs.storageLowPercent?Theme.error:Theme.accent,
                    icon:"",clickable:false}
        }'''+s[j:]
    s=replace(s,'return btPanel.label;', '''if (btPanel.connectedDevices.length > 0) {
                const pct=btPanel.getBatteryText(btPanel.connectedDevices[0])
                if(pct!=="")return pct+" · "+btPanel.label
            }
            return btPanel.label;''')
    return s.replace('"up "', '"Activo hace "').replace('"charging"', '"cargando"').replace('Qt.formatDate(root.nowDate, I18n.tr("dddd, d MMMM"))','Qt.locale("es_MX").toString(root.nowDate,"dddd, d MMMM")')
def targets():
    need(PANEL.is_file(),"No encuentro "+str(PANEL))
    need(shutil.which("easyeffects"),"Falta EasyEffects nativo.")
    need("block.natural + block.padY * 2" in raw(QS/"lucidcc/CcBlock.qml"),"CcBlock de Lucid incompatible")
    prefs=read(QS/"lucidprefs/prefs.json",{})
    blocks=set(x.strip() for x in str(prefs.get("systemBlocks","bigtiles,tiles")).split(","))
    need("toggles" in blocks or {"bigtiles","tiles"}<=blocks,"Activa los dos bloques de botones de Lucid antes de instalar.")
    out={}
    for name in ("Centro.py","audio.py","discord.py","frost.py"):
        p=APP/name;need(not p.exists(),"Carpeta de instalación ya ocupada · "+str(p))
        out[p]=(HERE/name).read_bytes()
    for name in ("FrostState.qml","FrostIsland.qml","lucidbar/FrostStrip.qml"):
        p=QS/name;need(not p.exists(),"Ya hay un componente con ese nombre · "+name)
        out[p]=(HERE/p.name).read_text().replace("__SCRIPT__",json.dumps(str(APP/"frost.py"))).encode()
    def change(name,k,x):
        p=QS/name
        out[p]=replace(p.read_text(),k,x).encode()
    change("LiveWall.qml","let still = Lockscreen.locked ||","let still = FrostState.busy || Lockscreen.locked ||")
    change("Notifs.qml","readonly property bool silenced: root.dnd ||","readonly property bool silenced: FrostState.busy || root.dnd ||")
    if (QS/"i18n/es.json").exists():
        change("I18n.qml",'readonly property string pref: Prefs.language || "auto"','readonly property string pref: "es"')
    if ANIM.is_file() and not ANIM.is_symlink():
        s=ANIM.read_text()
        if 'hl.curve("easeOutCubic"' in s:
            t,n=re.subn(r'(leaf = "workspaces(?:In|Out)?",\s+enabled = true,\s+)speed = 2\.5, bezier = "almostLinear", style = "slide"',r'\1speed = 2.9, bezier = "easeOutCubic", style = "slidefade 14%"',s)
            if n==3:out[ANIM]=t.encode()
    out[PANEL]=patch_panel(PANEL.read_text()).encode()
    change("shell.qml","ShellRoot {\n    id: root","ShellRoot {\n    id: root\n    FrostIsland {}")
    return out
def backup():
    CS.mkdir(parents=True,exist_ok=True)
    z=CS/(time.strftime("Frost-%Y%m%d-%H%M%S-")+str(time.time_ns()%1000000)+".zip")
    pick=[PANEL,QS/"I18n.qml",QS/"shell.qml",QS/"LiveWall.qml",QS/"Notifs.qml",QS/"Idle.qml",QS/"lucidprefs/prefs.json",
          QS/"lucidbar/TufAudio.qml",QS/"lucidbar/FrostStrip.qml",QS/"FrostState.qml",QS/"FrostIsland.qml",
          audio.CFG/"hypr/hyprland.lua",ANIM,CFG,THEME,HOME/".cache/current_wallpaper",HOME/".cache/current_live_wallpaper"]
    for d,glob in [(audio.PRESETS,"*.json"),(audio.CFG/"hypr/modules","*.lua"),(APP,"*.py"),(audio.CFG/"lucid","*.conf")]:
        pick.extend(sorted(d.glob(glob)))
    with zipfile.ZipFile(z,"x",compression=zipfile.ZIP_DEFLATED) as f:
        for p in dict.fromkeys(pick):
            if p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(HOME.resolve()) and p.stat().st_size<4*1024*1024:
                f.write(p,str(p.relative_to(HOME)))
    return z
def apply(changes):
    orig={p:before(p) for p in changes}
    made=[]
    try:
        for p,b in changes.items():
            need(before(p)==orig[p],"Cambió durante la operación · "+str(p))
            if b is None:p.unlink(missing_ok=True)
            else:audio.write(p,b)
            made.append(p)
    except BaseException:
        for p in reversed(made):
            if before(p)!=changes[p]:continue
            if orig[p] is None:p.unlink(missing_ok=True)
            else:audio.write(p,orig[p])
        raise
def install(sim=False):
    if MAN.exists():
        print("El Centro ya está instalado.");diagnose();return
    out=targets()
    _,added=audio.profiles()
    for p in added:need(before(p) is None,"Existe "+str(p))
    entries=[]
    files={}
    for i,(p,b) in enumerate(out.items()):
        old=before(p);folder=BASE/"archivos"
        if old is not None:files[folder/(str(i)+".antes")]=old
        files[folder/(str(i)+".nuevo")]=b
        entries.append([str(p),sha(old) if old is not None else None,sha(b)])
    print("Origen ·", "Selector 1.0" if audio.MARK in PANEL.read_text() else "Lucid")
    print("Perfiles nuevos ·",len(added),"· archivos gestionados ·",len(out))
    if sim:return
    z=backup()
    files[MAN]=json.dumps(entries,indent=2).encode()
    apply({**files,**added,**out})
    print("Instalado. Respaldo ·",z)
    print("Abre el centro de control. Si no se actualiza, guarda tu trabajo y vuelve a entrar a Hyprland.")
def repair(undo):
    need(MAN.is_file(),"No se encontró la instalación.")
    entries=read(MAN);changes={}
    for i,(name,old,new) in enumerate(entries):
        p=Path(name);b=before(p);found=sha(b) if b is not None else None
        need(found in (old,new,None),"Hay una edición posterior. Se conserva · "+name)
        want=old if undo else new
        if found==want:continue
        data=(BASE/"archivos"/(str(i)+(".antes" if undo else ".nuevo"))).read_bytes() if want else None
        need(not want or sha(data)==want,"Respaldo alterado · "+name)
        changes[p]=data
    if undo:
        changes=dict(reversed(list(changes.items())))
        changes[MAN]=None
    else:changes.update(audio.profiles()[1])
    print("Respaldo ·",backup());apply(changes)
    print("Panel anterior restaurado. Se conservan tus perfiles y copias." if undo else "Reparación terminada.")
def diagnose():
    print("Control Center 2.0 ·","instalado" if MAN.is_file() else "pendiente")
    for p,_,h in read(MAN,[]):
        if not Path(p).is_file() or sha(Path(p).read_bytes())!=h:print("Revisar ·",p)
    for label,tools in [("Panel","qs hyprctl"),("Sonido","easyeffects pactl pw-dump"),("Opcionales","mpv ffprobe powerprofilesctl nvidia-smi systemd-inhibit matugen")]:
        print(label,"· faltan",", ".join(t for t in tools.split() if not shutil.which(t)) or "ninguno")
    r=read(STATE,{})
    print("Agente ·", "en línea" if time.time()-r.get("time",0)<25 else "sin señal reciente")
    if r:
        for k in ("title","destination","audio","codec","gpu","charge","power","warn"):
            if r.get(k):print(" ",k,"·",r[k])
    print("Discord ·",cmd("systemctl","--user","is-active","tuf-steam-discord.service") or "sin servicio detectado")
    print("Energía ·",frost.power() or "sin servicio de perfiles")
    print("Indicadores de Lucid ·","presentes" if (QS/"lucidosd/Osd.qml").exists() else "no encontrados")
    print("Bloqueo sincronizado ·", "current_wallpaper" in raw(QS/"Lockscreen.qml"))
    print("Paleta ·",raw(THEME) or "matugen")
    print("Copias ·",CS)
    print("Registro ·",frost.LOG)
def colors(reset):
    memo=BASE/"tema.json";script=audio.CFG/"hypr/scripts/wallpaper/set-wallpaper.sh"
    wall=(raw(HOME/".cache/current_live_wallpaper").splitlines() or [""])[0]
    if not Path(wall).is_file() or not wall.lower().endswith((".mp4",".mov",".mkv",".webm",".m4v")):wall=raw(HOME/".cache/current_wallpaper")
    need(script.is_file() and Path(wall).is_file() and shutil.which("matugen"),"Falta el fondo actual, Matugen o el script de Lucid.")
    if reset:need(memo.exists() and raw(THEME)=="matugen","No hay cambio de paleta que revertir.")
    old=before(THEME)
    if not reset and not memo.exists():save(memo,dict(theme=old.decode() if old is not None else None))
    v=read(memo)["theme"] if reset else "matugen\n"
    def put(t):
        if t is None:THEME.unlink(missing_ok=True)
        else:audio.write(THEME,t)
    put(v.encode() if v is not None else None)
    try:sp.run(["bash",script,wall],check=True,timeout=100)
    except BaseException:put(old);raise
    if reset:memo.unlink()
    print("Paleta ·",raw(THEME) or "matugen")
def charge(limit):
    p=frost.charge()
    need(p is not None and raw(p).isdigit(),"El controlador no expone un límite compatible.")
    saved=BASE/"bateria.json"
    if limit=="restaurar":
        memo=read(saved,{})
        need(memo.get("path")==str(p) and raw(p)=="80","No hay un límite propio que restaurar.")
        v=memo["value"]
    else:
        v=80
        if raw(p)=="80":print("Ya está en 80 %.");return
        save(saved,dict(path=str(p),value=int(raw(p))))
    need(0<=v<=100,"Límite inválido")
    sp.run(["sudo","/usr/bin/tee",str(p)],input=str(v)+"\n",text=True,check=True)
    need(raw(p)==str(v),"El firmware no confirmó el límite.")
    if limit=="restaurar":saved.unlink()
    print("Límite confirmado ·",v,"%")
def main():
    os.umask(0o077)
    need(os.geteuid()!=0,"Ejecuta Centro.py como tu usuario, sin sudo.")
    parser=argparse.ArgumentParser(description=__doc__)
    g=parser.add_mutually_exclusive_group()
    for n in ("instalar","simular","estado","restaurar","reparar","respaldar","colores","deshacer-colores","fedora","discord","extras"):
        g.add_argument("--"+n,action="store_true")
    g.add_argument("--carga",choices=["80","restaurar"])
    g.add_argument("--modo",choices=["auto","game","local","tv","here","off"])
    a=parser.parse_args()
    if a.simular:return install(True)
    if a.modo:return frost.send("mode",a.modo)
    if a.discord:return sp.run([sys.executable,HERE/"discord.py","--instalar"],check=True)
    if a.extras:
        packages=[pkg for exe,pkg in (("easyeffects","easyeffects"),("mpv","mpv"),("pw-dump","pipewire-utils"),("pactl","pulseaudio-utils"),("ffprobe","ffmpeg-free")) if not shutil.which(exe)]
        if not shutil.which("kdialog") and not shutil.which("zenity"):packages.append("kdialog")
        if not cmd("rpm","-q","--qf","%{NAME}","lsp-plugins-lv2"):packages.append("lsp-plugins-lv2")
        if packages:sp.run(["sudo","dnf5","install",*packages],check=True)
        else:print("Componentes de audio y video detectados.")
        return
    if a.fedora:
        need(not PANEL.exists(),"Ya tienes Lucid. Usa --instalar.")
        sp.run([sys.executable,HERE/"base_fedora.py","--solo-escritorio"],check=True)
        need(PANEL.exists(),"Instalación de escritorio cancelada o incompleta.")
        sp.run([sys.executable,HERE/"Centro.py","--extras"],check=True)
    if a.estado or not any(vars(a).values()):return diagnose()
    BASE.mkdir(parents=True,exist_ok=True)
    with (BASE/"install.lock").open("a") as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if a.instalar or a.fedora:install()
        elif a.restaurar or a.reparar:repair(a.restaurar)
        elif a.respaldar:print("Respaldo ·",backup())
        elif a.colores or a.deshacer_colores:colors(a.deshacer_colores)
        elif a.carga:charge(a.carga)
if __name__=="__main__":
    try:main()
    except Exception as e:sys.exit("Aviso · "+str(e))

