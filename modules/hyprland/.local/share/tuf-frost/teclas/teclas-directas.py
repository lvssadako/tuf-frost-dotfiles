#!/usr/bin/env python3
"""Teclas directas F1–F12 para ASUS TUF, Hyprland Lua y Lucid. Ejecutar desde Kitty sin sudo."""
import argparse, datetime, json, os, re, select, shlex, shutil, subprocess, sys, tempfile, time
from pathlib import Path

HOME = Path.home()
CFG = HOME / ".config/hypr/hyprland.lua"
STATE = HOME / ".local/state/tuf-frost/teclas"
START = "-- >>> TUF Teclas ASUS 1"
END = "-- <<< TUF Teclas ASUS 1"
TAG = "TUF tecla "
# Códigos XKB de Linux (evdev + 8). Solo fila de función y teclas especiales.
F = {**{67+i:"F"+str(i+1) for i in range(10)},95:"F11",96:"F12"}
KEYS = {**F,122:"XF86AudioLowerVolume",123:"XF86AudioRaiseVolume",
    198:"XF86AudioMicMute",256:"XF86AudioMicMute",237:"XF86KbdBrightnessDown",
    238:"XF86KbdBrightnessUp",210:"XF86Launch3",156:"XF86Launch1"}
ACTIONS = [
 ("mute","F1 · Silenciar altavoces"),("kbd-","F2 · Bajar luz del teclado"),
 ("kbd+","F3 · Subir luz del teclado"),("aura","F4 · AURA"),
 ("fan","F5 · Ventilador / perfil"),("snap","F6 · Recorte de pantalla"),
 ("down","F7 · Bajar brillo de pantalla"),("up","F8 · Subir brillo de pantalla"),
 ("display","F9 · Ajustes de pantallas"),("pad","F10 · Activar o desactivar panel táctil"),
 ("sleep","F11 · Suspender"),("air","F12 · Modo avión"),
 ("vol-","Superior 1 · Bajar volumen"),("vol+","Superior 2 · Subir volumen"),
 ("mic","Superior 3 · Silenciar micrófono"),("rog","Superior 4 · Centro de control ASUS o Lucid")]
LABEL = dict(ACTIONS)
J = lambda s: json.dumps(s, ensure_ascii=False)
def run(*cmd,check=True):
    p = subprocess.run(cmd,text=True,capture_output=True,timeout=8)
    if check and p.returncode:
        raise RuntimeError((p.stderr or p.stdout or str(cmd[0])+" falló").strip()[:450])
    return p.stdout.strip() if not p.returncode else ""

def hy(*args):
    return run("hyprctl",*args)

def read(p):
    try: return p.read_text().strip()
    except OSError: return ""

def platform():
    return (read(Path("/sys/firmware/acpi/platform_profile")) or
        " ".join(read(p) for p in sorted(Path("/sys/class/platform-profile").glob("*/profile"))))

def active(unit):
    return run("systemctl","is-active",unit,check=False)=="active"

def backend():
    asusd = active("asusd")
    if asusd and any(active(s) for s in ["tuned","tuned-ppd","power-profiles-daemon"]):
        return "conflicto"
    if asusd and shutil.which("asusctl"):
        helptext = run("asusctl","profile","--help",check=False)
        if re.search(r"\bnext\b",helptext): return "asusctl"
    if not asusd and shutil.which("busctl"):
        for bus in ["org.freedesktop.UPower.PowerProfiles","net.hadess.PowerProfiles"]:
            props = [bus,"/"+bus.replace(".","/"),bus]
            info = run("busctl","--system","get-property",*props,"ActiveProfile",check=False)
            if info.startswith('s "'): return props
    return None

def cycle():
    b = backend()
    if b=="asusctl":
        run("asusctl","profile","next")
        print(run("asusctl","profile","get"))
        return
    if not isinstance(b,list):
        raise RuntimeError("Revisa los gestores de energía. No se cambió el perfil.")
    def get(prop):
        return run("busctl","--system","get-property",*b,prop)
    old = shlex.split(get("ActiveProfile"))[-1]
    names = {"power-saver":"Ahorro","balanced":"Equilibrado","performance":"Rendimiento"}
    offered = shlex.split(get("Profiles"))
    options = [v for v in names if v in offered]
    if len(options)<2 or old not in options:
        raise RuntimeError("No hay perfiles suficientes para alternar.")
    new = options[(options.index(old)+1)%len(options)]
    run("busctl","--system","set-property",*b,"ActiveProfile","s",new)
    time.sleep(.35)
    now = shlex.split(get("ActiveProfile"))[-1]
    print("Fedora · "+names.get(now,now)+("  /  Firmware · "+platform() if platform() else ""))

def binds():
    return [b for b in json.loads(hy("-j","binds")) if not b.get("modmask") and not b.get("submap")]

def errors():
    return {str(x).strip() for x in json.loads(hy("-j","configerrors") or "[]") if str(x).strip()}

def matches(row,n):
    key = row.get("key") or ""
    return row.get("keycode")==n or key.lower()=="code:"+str(n) or bool(KEYS[n] and key.lower()==KEYS[n].lower())

def unbind(nums,rows):
    out = set()
    for n in nums:
        out.add("code:"+str(n))
        if KEYS[n]: out.add(KEYS[n])
        for r in rows:
            k = r.get("key","")
            if k and matches(r,n) and k.lower()==KEYS[n].lower(): out.add(k)
    return ["hl.unbind("+J(k)+")" for k in sorted(out)]

def probe(rows):
    group = [68,69,122,123,237,238]
    found=[]
    print("Pulsa las teclas SIN Fn, una a la vez. Enter omite cada prueba.")
    with tempfile.TemporaryDirectory(prefix="tuf-test-") as tmp:
        file=Path(tmp)/"code"
        lines=unbind(group,rows)
        for n in group:
            cmd="echo "+str(n)+" > "+shlex.quote(str(file))
            lines.append(f'hl.bind("code:{n}", hl.dsp.exec_cmd({J(cmd)}), {{ description = "TUF prueba {n}" }})')
        try:
            hy("eval","; ".join(lines))
            if not {"TUF prueba "+str(n) for n in group}.issubset({r.get("description") for r in binds()}):
                raise RuntimeError("Hyprland no aceptó los atajos de prueba.")
            for name in ("F2","F3","Botón superior de bajar volumen","Botón superior de subir volumen"):
                file.unlink(missing_ok=True)
                print(name,flush=True)
                end=time.monotonic()+15
                while time.monotonic()<end and not read(file):
                    if select.select([sys.stdin],[],[],.08)[0]:
                        input()
                        break
                time.sleep(.22)
                code=int(read(file) or 0)
                found.append(code)
                print("  →",KEYS.get(code,"sin señal identificada"),code or "")
        finally:
            hy("reload")
            time.sleep(.65)
    if set(found[:2]).intersection(found[2:])-{0}:
        print("Hay códigos compartidos con volumen. Hyprland no puede distinguirlos solo por ese código.")
    elif found[:2]==[68,69]:
        print("F2 y F3 emiten las señales normales. La asignación directa es adecuada.")
    else:
        print("No se confirmaron F2 y F3 estándar. Comparte estos cuatro resultados.")

RADIOS=STATE/"radios.json"
def radio_on(name):
    if name=="bt":
        if not shutil.which("bluetoothctl"):
            if any(Path("/sys/class/bluetooth").glob("hci*")):
                raise RuntimeError("Falta bluetoothctl. No se cambió el modo avión.")
            return False
        info=run("bluetoothctl","show",check=False)
        if "Powered:" not in info and any(Path("/sys/class/bluetooth").glob("hci*")):
            raise RuntimeError("No se pudo consultar el estado de Bluetooth.")
        return bool(re.search(r"Powered:\s+yes",info))
    status=run("nmcli","-t","radio",name)
    if status not in ("enabled","disabled"): raise RuntimeError("Estado de radio desconocido · "+status)
    return status=="enabled"

def set_radio(name,on):
    state="on" if on else "off"
    if name=="bt": run("bluetoothctl","power",state)
    elif name in ("wifi","wwan"): run("nmcli","radio",name,state)
    else: raise ValueError("Radio desconocida")

def restore_radios():
    if not RADIOS.exists(): return
    saved=json.loads(RADIOS.read_text())
    if not isinstance(saved,list) or not set(saved)<={"bt","wifi","wwan"}: raise ValueError("Estado de radios inválido")
    failed=[]
    for name in saved:
        try: set_radio(name,True)
        except (RuntimeError,OSError,subprocess.SubprocessError): failed.append(name)
    if failed:
        atomic(RADIOS,J(failed),0o600)
        raise RuntimeError("No se recuperó "+", ".join(failed)+". Reintenta con F12.")
    RADIOS.unlink()

def airplane():
    import fcntl
    os.environ["LC_ALL"]="C"
    with (STATE/"radio.lock").open("a") as lock:
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: return
        if RADIOS.exists():
            restore_radios()
            print("Modo avión desactivado · radios restauradas")
            return
        online=[name for name in ("wifi","wwan","bt") if radio_on(name)]
        if not online:
            print("Todas las radios ya estaban desactivadas.")
            return
        atomic(RADIOS,J(online),0o600)
        try:
            for name in online: set_radio(name,False)
        except BaseException:
            restore_radios()
            raise
        print("Modo avión activado · F12 restaura las radios")

def keyboard_led():
    leds = sorted(Path("/sys/class/leds").glob("*kbd_backlight*"))
    return next((p for p in leds if "asus" in p.name.lower()),leds[0] if len(leds)==1 else None)

def keyboard_step(up):
    led=keyboard_led()
    if led and shutil.which("brightnessctl"):
        run("brightnessctl","-d",led.name,"set","+1" if up else "1-")
        print("Luz del teclado · "+read(led/"brightness")+"/"+read(led/"max_brightness"))
    elif shutil.which("asusctl") and active("asusd"):
        run("asusctl","leds","next" if up else "prev")
    else: raise RuntimeError("Luz del teclado no disponible. Revisa --diagnostico.")

def command(a,helper):
    if a=="fan":
        b = backend()
        if b=="conflicto": print("Aviso · asusd y otro gestor activos. No se modifica el perfil.")
        if b=="asusctl" or isinstance(b,list): return "python3 "+shlex.quote(str(helper))+" --perfil"
        print("Sin gestor compatible para alternar perfiles. F5 abrirá el centro de Lucid.")
        return "qs ipc call -- controlcentre toggle"
    if a=="aura":
        if active("asusd") and shutil.which("asusctl") and "--next-mode" in run("asusctl","aura","effect","--help",check=False):
            return "asusctl aura effect --next-mode"
        return None
    if a=="rog":
        if shutil.which("rog-control-center"): return "rog-control-center"
        print("Tecla superior 4 · se usará el centro de control de Lucid.")
        return "qs ipc call -- controlcentre toggle"
    if a in ("kbd-","kbd+","air"):
        return "python3 "+shlex.quote(str(helper))+" "+{"kbd-":"--bajar","kbd+":"--subir","air":"--avion"}[a]
    if a=="sleep": return "systemctl suspend"
    return {"mute":"wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle",
        "vol-":"wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-",
        "vol+":"wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+",
        "mic":"wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle",
        "snap":"qs ipc call -- snap toggle","display":"qs ipc call -- settings show displays",
        "down":"brightnessctl -c backlight set 5%-",
        "up":"brightnessctl -c backlight set +5%"}[a]

def plan(data,rows,helper):
    mapping={n:action for n,(action,_) in zip(F,ACTIONS)}
    mapping.update({122:"vol-",123:"vol+",256:"mic"})
    # Conservar M4 solo si la versión previa identificó su señal física.
    if START in data:
        old=data.split(START,1)[1].split(END,1)[0]
        match=re.search(r'hl.bind\("code:(156|210)"[^\n]+TUF tecla Superior 4',old)
        if match: mapping[int(match[1])]="rog"
        for key in (156,210):
            if any(('hl.bind("'+KEYS[key]+'"') in line and "TUF tecla Superior 4" in line for line in old.splitlines()):
                mapping[key]="rog"
    clear=set(mapping)|{198}
    lines,expected=[],{}
    led=keyboard_led()
    if led: print("LED de teclado ·",led.name)
    if not (led and shutil.which("brightnessctl")) and not (shutil.which("asusctl") and active("asusd")):
        print("AVISO · Falta el dispositivo de luz del teclado o brightnessctl. F2 y F3 requieren soporte para la luz del teclado.")
    for n,a in mapping.items():
        if a=="pad":
            pads = [p["name"] for p in json.loads(hy("-j","devices")).get("mice",[]) if "touchpad" in p.get("name","").lower()]
            if len(pads)==1:
                lines.append("local padOn = true")
                act = 'function() padOn = not padOn; hl.device({name = '+J(pads[0])+', enabled = padOn}) end'
            else:
                print("F10 · Sin un touchpad único, abre los ajustes de entrada de Lucid.")
                act='hl.dsp.exec_cmd("qs ipc call -- settings show input")'
        else:
            cmd=command(a,helper)
            if a=="air" and not shutil.which("nmcli"): cmd=None
            if not cmd or not shutil.which(shlex.split(cmd)[0]):
                msg=LABEL[a]+" · falta soporte o programa"
                print("Pendiente ·",msg)
                cmd="true"
            act="hl.dsp.exec_cmd("+J(cmd)+")"
        label=TAG+LABEL[a]
        opts="description = "+J(label)
        if a in ("down","up","vol-","vol+"): opts+=", repeating = true"
        lines.append(f'hl.bind("{KEYS[n]}", {act}, {{ {opts} }})')
        expected[n]=label
    # F20 y KEY_MICMUTE pueden compartir símbolo. Comprobar el símbolo una sola vez.
    return "\n".join([START,"do"]+unbind(clear,rows)+lines+["end",END,""]),expected,clear-{198}

def strip(data):
    if START not in data and END not in data: return data
    if data.count(START)!=1 or data.count(END)!=1 or data.index(END)<data.index(START):
        raise ValueError("No se reconocen los límites del ajuste anterior.")
    a,b = data.index(START),data.index(END)+len(END)
    return data[:a]+data[b:].removeprefix("\n")

def insert(data,block):
    clean = strip(data)
    tail = re.search(r"(?m)^return\b[^\n]*\s*\Z",clean)
    at = tail.start() if tail else len(clean)
    return clean[:at]+("" if clean[:at].endswith("\n") else "\n")+block+clean[at:]

def atomic(path,text,mode):
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        tmp = Path(folder)/"new"
        tmp.write_text(text)
        tmp.chmod(mode)
        os.replace(tmp,path)

def apply(data,new,expected,clear):
    olderrors=errors()
    if CFG.read_text()!=data: raise RuntimeError("El archivo cambió durante la prueba. Vuelve a ejecutarla.")
    backup=STATE/("hyprland-"+datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")+".lua")
    backup.write_text(data)
    backup.chmod(0o600)
    print("Copia ·",backup)
    mode = CFG.stat().st_mode & 0o777
    atomic(CFG,new,mode)
    try:
        hy("reload")
        time.sleep(.8)
        err = errors()-olderrors
        if err: raise RuntimeError(" · ".join(sorted(err))[:480])
        rows=binds()
        for n in clear:
            found=[r.get("description") for r in rows if matches(r,n)]
            if found!=([expected[n]] if n in expected else []):
                raise RuntimeError("Atajo ausente o duplicado · código "+str(n))
    except BaseException:
        if CFG.read_text()==new:
            atomic(CFG,data,mode)
            hy("reload")
            print("Se recuperó la configuración anterior.")
        raise
    print("Hyprland recargado. Atajos verificados ·",len(expected))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group()
    for flag in ("restaurar","diagnostico","perfil","avion","bajar","subir","probar"):
        group.add_argument("--"+flag,action="store_true")
    args=parser.parse_args()
    if os.geteuid()==0: raise RuntimeError("Ejecuta como usuario normal, sin sudo.")
    if args.perfil: return cycle()
    if args.avion:
        STATE.mkdir(parents=True,exist_ok=True,mode=0o700)
        return airplane()
    if args.bajar or args.subir: return keyboard_step(args.subir)
    if not os.getenv("HYPRLAND_INSTANCE_SIGNATURE") or not shutil.which("hyprctl"):
        raise RuntimeError("Ejecuta desde Kitty dentro de Hyprland.")
    if not CFG.is_file() or CFG.is_symlink(): raise RuntimeError("Se necesita hyprland.lua regular de TUF Frost.")
    data=CFG.read_text()
    clean=strip(data)
    STATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    if args.restaurar:
        if RADIOS.exists():
            os.environ["LC_ALL"]="C"
            restore_radios()
        if data!=clean: apply(data,clean,{},set())
        print("Retirado el bloque de TUF Teclas. Se conservan las demás personalizaciones.")
        return
    rows=binds()
    print("Equipo ·",read(Path("/sys/class/dmi/id/product_name")))
    print("Perfil de plataforma ·",platform() or "no publicado")
    for p in Path("/sys/class/platform-profile").glob("*/choices"): print("Perfiles ·",read(p))
    print("Atajos actuales de función y multimedia sin modificadores")
    for r in rows:
        if any(matches(r,n) for n in KEYS):
            print(r.get("key") or r.get("keycode"),r.get("description") or r.get("dispatcher"))
    if args.diagnostico:
        print("Activos ·", [s for s in ("asusd","tuned","tuned-ppd","power-profiles-daemon") if active(s)])
        print("Iluminación ·", [p.name for p in Path("/sys/class/leds").glob("*kbd_backlight*")])
        print("Herramientas ·", [s for s in ("asusctl","rog-control-center","qs","brightnessctl","wpctl","nmcli","bluetoothctl") if shutil.which(s)])
        return
    if args.probar: return probe(rows)
    helper=STATE/"teclas-directas.py"
    block,expected,clear=plan(data,rows,helper)
    print("Asignaciones directas en Hyprland, sin Fn. Se conservan combinaciones con Alt, Ctrl, Shift y Super.")
    for label in expected.values(): print("  "+label.removeprefix(TAG))
    print("F11 suspenderá el equipo. F12 desconectará las radios inalámbricas, incluido Bluetooth.")
    print("Estas teclas sustituyen las funciones normales de las aplicaciones mientras el perfil esté activo.")
    if input("¿Aplicar el perfil? [s/N] ").strip().lower()!="s": return
    atomic(helper,Path(__file__).read_text(),0o700)
    apply(data,insert(data,block),expected,clear)
    print("Prueba F2 y F3 sin Fn. Si siguen cambiando el volumen, ejecuta este archivo con --probar.")
if __name__=="__main__":
    try: main()
    except (EOFError,KeyboardInterrupt): print("\nCancelado."); sys.exit(1)
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as exc:
        if any(x in sys.argv for x in ("--perfil","--subir","--bajar","--avion")): print(str(exc)[:180])
        else: print("Aviso ·",exc)
        sys.exit(1)
