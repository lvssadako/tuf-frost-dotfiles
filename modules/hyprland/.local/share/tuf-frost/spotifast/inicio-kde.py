#!/usr/bin/env python3
import os, subprocess, time, sys
from pathlib import Path
BUS=["/usr/bin/busctl","--user","--timeout=6s"]
DB=["org.freedesktop.DBus","/org/freedesktop/DBus","org.freedesktop.DBus"]
SERVICE="org.freedesktop.secrets"
def call(method,*args):
    r=subprocess.run(BUS+["call"]+DB+[method]+list(args),capture_output=True,text=True,timeout=9)
    return r.stdout.strip() if not r.returncode else ""
def owner(name):
    return call("GetConnectionUnixProcessID","s",name)
def active():
    return call("NameHasOwner","s",SERVICE)=="b true"
def kde():
    proc=owner(SERVICE)
    return bool(proc and proc in (owner("org.kde.secretservicecompat"),owner("org.kde.ksecretd")))
def enabled():
    for group,key in (("Wallet","Enabled"),("KSecretD","Enabled"),("org.freedesktop.secrets","apiEnabled")):
        if Path("/usr/bin/kreadconfig6").is_file():
            p=subprocess.run(["/usr/bin/kreadconfig6","--file","kwalletrc","--group",group,
                              "--key",key,"--default","true"],capture_output=True,text=True,timeout=4)
            if p.stdout.strip().lower() in ("false","no","0","off"):
                print("Opción desactivada en kwalletrc ·",group,key)
                return False
    return True
def start():
    if not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):return 1
    if active():return 0 if kde() else 3
    if not enabled():return 4
    names=call("ListActivatableNames")
    if not names:return 2
    if SERVICE in names.split('"'):
        print("Hay un proveedor alternativo activable. Se conserva.")
        return 3
    # Usar el iniciador original de KDE únicamente con el socket de la sesión de este usuario.
    sock=Path("/run/user")/str(os.getuid())/"kwallet5.socket"
    init=Path("/usr/libexec/pam_kwallet_init")
    if (os.getenv("PAM_KWALLET5_LOGIN")==str(sock) and sock.is_socket() and
        sock.stat().st_uid==os.getuid() and not sock.is_symlink() and init.is_file()):
        try:subprocess.run([str(init)],capture_output=True,timeout=5)
        except subprocess.TimeoutExpired:pass
        for _ in range(12):
            if active():break
            time.sleep(.15)
    if not active():
        call("StartServiceByName","su","org.kde.secretservicecompat","0")
        for _ in range(25):
            if active():break
            time.sleep(.15)
    # En algunos inicios de Hyprland el bus aún no heredó la pantalla Wayland.
    if (not active() and not owner("org.kde.secretservicecompat") and
        not owner("org.kde.ksecretd") and os.getenv("WAYLAND_DISPLAY") and
        call("NameHasOwner","s",SERVICE)=="b false"):
        subprocess.Popen(["/usr/bin/ksecretd"],start_new_session=True,
                         stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for _ in range(25):
            if active():break
            time.sleep(.15)
    if not active():return 2
    return 0 if kde() else 3
if __name__=="__main__":sys.exit(start())
