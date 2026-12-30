#!/usr/bin/env python3
"""F4 solo RGB para asusd 6.5.0 y el teclado TUF mediante la interfaz de ASUS en D-Bus.
Ejecutar en Kitty sin sudo. No escribe el brillo, no modifica Lucid ni Hyprland.
"""
import argparse, fcntl, hashlib, json, os, re, shlex, subprocess, sys, tempfile, time
from pathlib import Path

BASE=Path.home()/".local/state/tuf-frost/aura-f4"
HELPER=BASE/"colores-v1.py"
BACKUP=BASE/"antes-de-solo-color.bak"
CFG=Path.home()/".config/hypr/hyprland.lua"
LOG=BASE/"solo-color.json"
INDEX=BASE/"indice"
KNOWN={"eaaa009527b07b32273800b34a9dad3c6de3213d55d158a5607e2d849d2726bd",
       "f78aaab116ea9de90c76d6d5d2b36e68af09b309f93ea72eec060bb5227a6a54"}
COLORS=["0080ff","00ffb3","b44cff","ff277c","ff1800","ff9a00","ffffff"]
BUS=["/usr/bin/busctl","--system","--timeout=3s"]
TARGET=["xyz.ljones.Asusd","/xyz/ljones/aura/tuf","xyz.ljones.Aura"]
LEDS=Path("/sys/class/leds")

def require(ok,why):
    if not ok:raise RuntimeError(why)

def run(*cmd):
    p=subprocess.run(cmd,text=True,capture_output=True,timeout=6)
    if p.returncode:raise RuntimeError((p.stderr or p.stdout or "No respondió "+cmd[0]).strip()[:380])
    return p.stdout.strip()

def save(path,data):
    require(not path.is_symlink(),"Se conserva el enlace "+str(path))
    with tempfile.TemporaryDirectory(dir=BASE) as d:
        tmp=Path(d)/"nuevo"
        tmp.write_bytes(data if isinstance(data,bytes) else data.encode())
        tmp.chmod(0o600)
        os.replace(tmp,path)

def original(data):
    return hashlib.sha256(data).hexdigest() in KNOWN

def device():
    devices=[p for p in LEDS.glob("*kbd_backlight*") if "asus" in p.name.lower() and (p/"kbd_rgb_mode").exists()]
    require(len(devices)==1,"No se encontró una única interfaz RGB de teclado ASUS TUF. No se enviaron colores.")
    dev=devices[0]
    require((dev/"max_brightness").read_text().strip()=="3","Escala de luz del teclado no reconocida.")
    return dev

def read_level(dev):
    n=int((dev/"brightness").read_text().strip())
    require(n in range(4),"Nivel del teclado no reconocido.")
    return n

def check_asus():
    # En 6.5.0 LaptopKeyboardTuf es el tipo 2. Nunca dirigir a un HID USB.
    require(run("/usr/bin/rpm","-q","--qf","%{VERSION}","asusctl")=="6.5.0",
            "Esta versión se comprobó con asusctl 6.5.0. Usa --restaurar si actualizaste asusctl.")
    kind=run(*BUS,"get-property",*TARGET,"DeviceType")
    require(kind=="u 2","La interfaz no corresponde al teclado TUF esperado · "+kind)
    api=run(*BUS,"introspect",*TARGET)
    require(re.search(r"(?m)^\s*\.?DirectAddressingRaw\s+method\s+aay\s",api),
            "asusd no ofrece la función de color directo esperada.")

def rgb(n):
    # Formato de LedUsbPackets::new_zoned(false) de rog-aura 6.5.0.
    # En la ruta TUF, write_effect_block usa solo los tres componentes RGB.
    row=bytearray(64)
    row[:4]=bytes([0x5d,0xbc,1,1])
    row[9:12]=bytes.fromhex(COLORS[n])
    run(*BUS,"call",*TARGET,"DirectAddressingRaw","aay","1","64",*map(str,row))

def press():
    with (BASE/"tecla.lock").open("a") as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        report={"pulso":time.time_ns()}
        try:
            dev=device()
            start=read_level(dev)
            report["antes"]=start
            require(start>0,"Teclado apagado. Enciende la iluminación con F3.")
            check_asus()
            old=INDEX.read_text().strip() if INDEX.is_file() else ""
            n=(int(old)+1)%len(COLORS) if old in list("0123456") else 0
            rgb(n)
            report["color"]=COLORS[n]
            report["despues"]=read_level(dev)
            save(INDEX,str(n))
        except Exception as exc:report["error"]=str(exc)
        save(LOG,json.dumps(report,ensure_ascii=False))

def binding():
    require(os.getenv("HYPRLAND_INSTANCE_SIGNATURE"),"Abre Kitty dentro de Hyprland.")
    data=CFG.read_text()
    expected=json.dumps("/usr/bin/python3 "+shlex.quote(str(HELPER)),ensure_ascii=False)
    require(any('hl.bind("F4",' in line and expected in line for line in data.splitlines()),
            "F4 no llama al asistente de colores de TUF Frost. Se conserva la configuración.")
    rows=json.loads(run("hyprctl","-j","binds"))
    hits=[r for r in rows if not r.get("modmask") and not r.get("submap")
          and (str(r.get("key","")).lower() in ("f4","code:70") or r.get("keycode")==70)]
    require(len(hits)==1 and hits[0].get("description")=="TUF tecla F4 · AURA",
            "F4 tiene una asignación diferente o duplicada. No se hicieron cambios.")

def physical_test(dev):
    start=read_level(dev)
    require(start==3,"Sube el brillo con F3 hasta 3/3 antes de iniciar.")
    since=time.time_ns()
    print("Pulsa F4 sola una vez en los próximos 20 segundos. Espera sin pulsar F2 ni F3.",flush=True)
    deadline=time.monotonic()+20
    levels=[start]
    result=None
    while time.monotonic()<deadline:
        val=read_level(dev)
        if val!=levels[-1]:levels.append(val)
        if result is None and LOG.is_file():
            event=json.loads(LOG.read_text())
            if event["pulso"]>=since:
                result=event
                deadline=time.monotonic()+1.6
        time.sleep(.02)
    print("Brillo observado ·"," → ".join(str(v)+"/3" for v in levels))
    require(result is not None,"No se recibió la pulsación de F4 en el asistente.")
    require("error" not in result,result.get("error",""))
    require(len(levels)==1 and result["antes"]==result["despues"]==start,
            "El brillo cambió incluso con una orden exclusiva de color. Se requiere revisar el teclado o un segundo atajo.")
    print("Color solicitado · #"+result["color"])
    ok=input("¿Cambió el color sin indicador de brillo y se mantuvo la intensidad? [s/N] ")
    require(ok.strip().lower() in ("sí","si","s"),"Prueba sin confirmar.")

def install(args):
    require(HELPER.is_file() and not HELPER.is_symlink() and not BASE.is_symlink(),
            "No se localizó el asistente original de F4 instalado en TUF Frost.")
    new=Path(__file__).read_bytes()
    old=HELPER.read_bytes()
    if args.restaurar:
        require(old==new and BACKUP.is_file() and not BACKUP.is_symlink() and original(BACKUP.read_bytes()),
                "No se reconoce la instalación o el respaldo. Se conservan los archivos actuales.")
        save(HELPER,BACKUP.read_bytes())
        print("Se restauró el asistente anterior. Se conserva el último color visible.")
        return
    binding()
    dev=device()
    print("Teclado ·",dev.name,"·",str(read_level(dev))+"/3")
    if args.diagnostico and LOG.exists():print("Última pulsación ·",LOG.read_text())
    check_asus()
    print("Interfaz de color directo TUF disponible.")
    if args.diagnostico:return
    require(original(old) or old==new,"Tu asistente de F4 tiene cambios que se deben conservar.")
    require(read_level(dev)==3,"Sube el brillo a 3/3 con F3 y vuelve a ejecutar el script.")
    if old==new:
        print("El asistente de color directo ya está instalado.")
        return
    if not os.path.lexists(BACKUP): save(BACKUP,old)
    require(not BACKUP.is_symlink() and BACKUP.read_bytes()==old,"Hay un respaldo diferente. Se conserva.")
    print("Copia ·",BACKUP)
    require(HELPER.read_bytes()==old,"El archivo cambió durante la comprobación.")
    try:
        save(HELPER,new)
        physical_test(dev)
    except BaseException:
        if HELPER.read_bytes()==new:
            save(HELPER,old)
            print("Se recuperó el asistente anterior de F4.")
        raise
    print("Listo · F4 cambia el color directamente. F2 y F3 mantienen su función.")

def main():
    require(os.geteuid()!=0,"Ejecuta con python3 sin sudo.")
    if Path(__file__).resolve()==HELPER:
        press()
        return
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--restaurar",action="store_true",help="Restituye el asistente de F4 anterior.")
    group.add_argument("--diagnostico",action="store_true",help="Consulta la interfaz sin enviar órdenes de color.")
    args=parser.parse_args()
    require(BASE.is_dir(),"No se encontró la instalación de TUF-F4-Aura.")
    with (BASE/"instalar.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        install(args)

if __name__=="__main__":
    try:main()
    except (OSError,ValueError,RuntimeError,KeyboardInterrupt,EOFError,subprocess.SubprocessError) as e:
        sys.exit("Aviso · "+(str(e) or "Cancelado."))
