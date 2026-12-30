#!/usr/bin/env python3
import shlex, subprocess, sys
def bus(*cmd):
    p=subprocess.run(["/usr/bin/busctl","--system","--timeout=5s",*cmd],text=True,capture_output=True,timeout=8)
    return shlex.split(p.stdout) if not p.returncode else []
def profiles():
    for name in ("org.freedesktop.UPower.PowerProfiles","net.hadess.PowerProfiles"):
        service=[name,"/"+name.replace(".","/"),name]
        active=bus("get-property",*service,"ActiveProfile")
        if len(active)!=2 or active[0]!="s": continue
        data=bus("get-property",*service,"Profiles")
        available=[n for n in ("power-saver","balanced","performance") if n in data]
        if active[1] in available: return service,active[1],available
    raise RuntimeError("No se encontró el selector de perfiles de Fedora. Revisa tuned-ppd o power-profiles-daemon.")
def cycle():
    service,old,options=profiles()
    if len(options)<2: raise RuntimeError("Fedora solo ofrece un perfil.")
    new=options[(options.index(old)+1)%len(options)]
    subprocess.run(["/usr/bin/busctl","--system","--timeout=5s","set-property",*service,"ActiveProfile","s",new],check=True,timeout=8)
if __name__=="__main__":
    try: cycle()
    except (RuntimeError,subprocess.SubprocessError,OSError) as exc: sys.exit(str(exc))
