"""Lecturas locales del HUD. Ninguna magnitud ausente se sustituye por cero."""
import ctypes as ct
import json
import math
import os
from pathlib import Path
import re
import stat
import select
import struct
import sys
import time

APPS = ("com.valvesoftware.Steam", "com.heroicgameslauncher.hgl", "com.mojang.Minecraft")
CLOCK = struct.Struct("<4097Q")
SECOND = 1_000_000_000
STREAM = re.compile(r"tuf-frost-frames-(\d+)-[A-Za-z0-9]{6}")


def text(path):
    try:
        return path.read_text().strip()
    except OSError:
        return ""


def cpu_temperature():
    for node in Path("/sys/class/hwmon").glob("hwmon*"):
        if text(node/"name") not in ("k10temp", "zenpower", "coretemp", "cpu_thermal"):
            continue
        inputs = list(node.glob("temp*_input"))
        for label in ("Tctl", "Tdie", "Package id 0", ""):
            for item in inputs:
                if text(item.with_name(item.name.replace("_input", "_label"))) == label:
                    return item
    return None


def cpu_ticks():
    lines = text(Path("/proc/stat")).splitlines()
    fields = [int(v) for v in lines[0].split()[1:9]] if lines else []
    return (sum(fields), fields[3]+fields[4]) if len(fields)>=5 else None


def cpu_load(a, b):
    if a and b and b[0]>a[0]:
        return round(100*max(0, min(1, 1-(b[1]-a[1])/(b[0]-a[0]))))
    return None


def ram_used():
    fields = {}
    for line in text(Path("/proc/meminfo")).splitlines():
        key, _, value = line.partition(":")
        if key in ("MemTotal", "MemAvailable"):
            fields[key] = int(value.split()[0])
    if len(fields)==2:
        return round((fields["MemTotal"]-fields["MemAvailable"])/1048576, 1)
    return None


class Nvidia:
    class Util(ct.Structure):
        _fields_ = [("gpu",ct.c_uint),("memory",ct.c_uint)]

    class Memory(ct.Structure):
        _fields_ = [(k,ct.c_ulonglong) for k in ("total","free","used")]

    def __init__(self):
        self.lib = None
        self.retry = 0
        self.handle = ct.c_void_p()

    def connect(self):
        if time.monotonic()<self.retry:
            return
        self.retry = time.monotonic()+5
        try:
            lib = ct.CDLL("libnvidia-ml.so.1")
            if lib.nvmlInit_v2()!=0:
                return
            if lib.nvmlDeviceGetHandleByIndex_v2(0,ct.byref(self.handle))!=0:
                lib.nvmlShutdown()
                return
            self.lib = lib
        except (OSError, AttributeError):
            pass

    def read(self):
        if not self.lib:
            self.connect()
        if not self.lib:
            return {}
        u, t, mem = self.Util(),ct.c_uint(),self.Memory()
        result = {}
        try:
            if not self.lib.nvmlDeviceGetUtilizationRates(self.handle,ct.byref(u)):
                result["gpu"]=u.gpu
            if not self.lib.nvmlDeviceGetTemperature(self.handle,0,ct.byref(t)):
                result["gpuTemp"]=t.value
            if not self.lib.nvmlDeviceGetMemoryInfo(self.handle,ct.byref(mem)):
                result.update(vram=round(mem.used/2**30,1), capacity=round(mem.total/2**30,1))
        except AttributeError:
            pass
        if not result:
            self.close()
        return result

    def close(self):
        if self.lib:
            self.lib.nvmlShutdown()
            self.lib=None


def read_samples(path):
    try:
        fd=os.open(path, os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        try:
            info=os.fstat(fd)
            if info.st_uid!=os.getuid() or not stat.S_ISREG(info.st_mode) or info.st_size!=CLOCK.size:
                return []
            for _ in range(3):
                data=os.pread(fd,CLOCK.size,0)
                if len(data)==CLOCK.size and data[:8]==os.pread(fd,8,0):
                    count,*times=CLOCK.unpack(data)
                    if count<=4096:
                        return times[:count]
                    pivot=count%4096
                    return times[pivot:]+times[:pivot]
        finally:
            os.close(fd)
    except OSError:
        pass
    return []


def summarize(times, now):
    if len(times)<2 or not 0 <= now-times[-1] < SECOND:
        return {}
    # Tras suspender, minimizar o recrear el swapchain, descartar el tramo anterior.
    last=times[-1]
    dt=[]
    for i in range(len(times)-1,0,-1):
        delta=times[i]-times[i-1]
        if not 0<delta<SECOND or last-times[i-1]>10*SECOND:
            break
        dt.append(delta)
    if not dt:
        return {}
    span=0
    for n,duration in enumerate(dt,1):
        span+=duration
        if span>=SECOND:
            break
    low=None
    if len(dt)>=100:
        worst=sorted(dt,reverse=True)[:math.ceil(len(dt)*.01)]
        low=round(SECOND*len(worst)/sum(worst))
    return dict(fps=round(SECOND*n/span), low=low, ms=round(span/n/1e6,1),
                graph=[round(ns/1e6,2) for ns in reversed(dt[:144])])


def cache_dirs():
    return [Path.home()/".var/app"/app/"cache" for app in APPS]+[
        Path(os.getenv("XDG_CACHE_HOME") or Path.home()/".cache")]


def focus_ids(pid, proc=Path('/proc')):
    # Steam pressure-vessel may introduce an intermediate namespace below Flatpak.
    if not pid:
        return (), ''
    info = proc/str(pid)
    ids = (pid,)
    for line in text(info/'status').splitlines():
        if line.startswith("NSpid:"):
            ids = tuple(int(n) for n in line.split()[1:] if n.isdecimal()) or ids
            break
    group = text(info/'cgroup')
    app = next((a for a in APPS if a in group), '')
    return ids, app


def frames(dirs, now=None, focused=0, app=''):
    # Si hay más de una fuente, preferir el proceso enfocado a un lanzador de fondo.
    realtime=now is None
    now=now if now is not None else time.monotonic_ns()
    ids = (focused,) if isinstance(focused, int) else focused
    best=()
    ambiguous=False
    result={}
    for folder in dirs:
        for path in folder.glob("tuf-frost-frames-*"):
            match=STREAM.fullmatch(path.name)
            if not match:
                continue
            if app and app not in folder.parts and ".var" in folder.parts:
                continue
            # CLOCK_MONOTONIC restarts at boot. Abandoned files can otherwise
            # look live for a second at exactly the same uptime the next day.
            if realtime:
                try:
                    if time.time_ns() - path.stat(follow_symlinks=False).st_mtime_ns > now + 2*SECOND:
                        continue
                except OSError:
                    continue
            times=read_samples(path)
            if len(times)<2 or times[-1]>now+SECOND//10 or times[-1]<=now-SECOND:
                continue
            metrics=summarize(times,max(now,times[-1]))
            if not metrics:
                continue
            pid = int(match[1])
            rank = ids.index(pid)+1 if pid in ids else 0
            if best and rank == best[0] == 0 and any(ids):
                ambiguous=True
            score=(rank,metrics["fps"],times[-1])
            if score>best:
                best,result=score,dict(metrics,framePid=pid,frameSource=folder.parent.name if folder.parent.name in APPS else "local")
    if ambiguous and not best[0]:
        return {}
    return result


def sample():
    gpu=Nvidia()
    sensor=cpu_temperature()
    dirs=cache_dirs()
    previous=cpu_ticks()
    time.sleep(.12)
    settings={}
    focused,app=(),""
    stream="--stream" in sys.argv
    try:
        tick=0
        while True:
            if stream and select.select([sys.stdin],[],[],0)[0]:
                data=os.read(0,4096)
                if not data:
                    break
                last=data.splitlines()[-1]
                if last.isdigit():
                    focused,app=focus_ids(int(last))
            if tick%4==0:
                current=cpu_ticks()
                temp=text(sensor) if sensor else ""
                settings=dict(cpu=cpu_load(previous,current),ram=ram_used(),
                              cpuTemp=round(int(temp)/1000) if temp.isdecimal() else None,**gpu.read())
                previous=current
            print(json.dumps({**settings,**frames(dirs,focused=focused,app=app)},allow_nan=False),flush=True)
            if "--once" in sys.argv:
                break
            time.sleep(.25)
            tick+=1
    finally:
        gpu.close()


if __name__=="__main__":
    try:
        sample()
    except BrokenPipeError:
        pass
