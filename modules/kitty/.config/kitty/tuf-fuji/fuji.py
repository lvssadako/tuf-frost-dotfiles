#!/usr/bin/env python3
"""Saludo de TUF Frost para ventanas locales de Kitty. Python estándar."""
import base64, fcntl, os, platform, pwd, re, shutil, struct, sys, termios, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
def text(p):
    try:return Path(p).read_text(errors="replace").strip()
    except OSError:return ""
def clean(s):
    return " ".join("".join(c for c in str(s) if c.isprintable()).split())
def width(c):
    return 0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in ("F","W") else 1
def cut(s,n):
    s=clean(s)
    if sum(map(width,s))<=n:return s
    t=""
    for c in s:
        if width(c)>=n:break
        n-=width(c);t+=c
    return t+"…"
def graphics():
    cards=[]
    for p in Path("/sys/class/drm").glob("card[0-9]*/device"):
        ven,dev=text(p/"vendor"),text(p/"device")
        if (ven,dev)==("0x10de","0x28e1"):return "GeForce RTX 4050 Laptop"
        label={"0x1002":"AMD Radeon","0x10de":"NVIDIA","0x8086":"Intel"}.get(ven)
        if label and label not in cards:cards.append(label)
    for p in Path("/proc/driver/nvidia/gpus").glob("*/information"):
        match=re.search(r"^Model:\s*(.+)",text(p),re.M)
        if match:return match[1].replace("NVIDIA GeForce ","GeForce ").replace(" Laptop GPU"," Laptop")
    return " + ".join(cards) or "Gráficos integrados"
def facts(shell):
    try:
        release=platform.freedesktop_os_release()
        system=release.get("NAME","Linux")+" "+release.get("VERSION_ID","")
    except (OSError,AttributeError):system="Linux"
    mem={k:int(v) for k,v in re.findall(r"^(MemAvailable|MemTotal):\s*(\d+)",text("/proc/meminfo"),re.M)}
    total=mem.get("MemTotal",0)
    ram=("%.1f / %.1f GiB"%((total-mem.get("MemAvailable",0))/2**20,total/2**20)) if total else "—"
    proc=re.search(r"^model name\s*:\s*(.+)",text("/proc/cpuinfo"),re.M)
    cpu=re.split(r" (?:w/|with |@ )",proc[1])[0] if proc else platform.machine()
    cpu=re.sub(r" \(?(?:R|TM)\)?\b","",cpu).replace("(R)","").replace("(TM)","")
    env=os.environ
    desktop="Hyprland" if env.get("HYPRLAND_INSTANCE_SIGNATURE") else env.get("XDG_CURRENT_DESKTOP","Linux").split(":")[0]
    session="Wayland" if env.get("WAYLAND_DISPLAY") else env.get("XDG_SESSION_TYPE","")
    disk=shutil.disk_usage(Path.home())
    energy=""
    for batt in sorted(Path("/sys/class/power_supply").glob("BAT*")):
        pct=text(batt/"capacity")
        if pct.isdecimal():
            energy=pct+" %"+{"Charging":" · cargando","Discharging":" · en uso","Full":" · completa","Not charging":" · conectada"}.get(text(batt/"status"),"")
            break
    data=[("Sistema",system),("Kernel",platform.release().split(".x86_64")[0]),
          ("Escritorio",desktop+(" · "+session if session else "")),("Terminal","Kitty · "+shell),
          ("CPU",cpu),("GPU",graphics()),("Memoria",ram),("Disco",f"{disk.free/2**30:.0f} GiB libres")]
    if energy:data.append(("Batería",energy))
    return pwd.getpwuid(os.getuid()).pw_name,platform.node().split(".")[0],data

def render(cols,rows,cw,ch,info):
    user,host,items=info
    ink=lambda code,s:f"\033[{code}m{s}\033[0m"
    ice=lambda s:ink("1;94",s)
    pink=lambda s:ink("1;95",s)
    muted=lambda s:ink("90",s)
    if rows<4 or cols<12:return ""
    if cols<24 or rows<6:return " "+pink("✿")+" "+ice(cut(user,cols-5))+"\n"
    compact=(ROOT/"compacto").exists()
    ratio=max(1.15,min(3,ch/cw))
    path=base64.b64encode(os.fsencode(ROOT/"Fuji.png")).decode("ascii")
    def heading(n):
        if n<18:return pink("✿")+" "+ice(cut(user,n-2))
        a=ice(cut(user,n//3))+muted(" @ ")+ink(97,cut(host,n-n//3-3))
        if n>=35 and sum(map(width,user+host))+14<n:a+=muted("   ·   ")+pink("夜桜")
        return a
    def block(n,values):
        lines=[heading(n),muted("─"*min(n,34))]
        pad=12 if n>=32 else 10
        for key,value in values:
            label={"Escritorio":"Entorno"}.get(key,key) if pad==10 else key
            lines.append(ink(94 if key in ("Sistema","Kernel","Escritorio","Terminal") else 96,label.ljust(pad))+ink(37,cut(value,n-pad)))
        return lines
    dots="  ".join(ink(i,"●") for i in (94,96,92,93,95,91))
    # Reservar sitio para una línea libre y el prompt de una o dos líneas.
    budget=rows-3
    top=0
    if not compact and cols>=60 and budget>=len(items)+2:
        count=len(items)+2
        palette=budget>=count+2
        if palette:count+=2
        iw=min(round(count*ratio),cols-34,36)
        ih=min(count,max(1,round(iw/ratio)))
        x=2;left=iw+5
        content=block(cols-left-1,items)
        if palette:content+=["",dots]
        top=(count-ih)//2
    elif not compact and cols>=26 and budget>=len(items)+9:
        # Una columna con el dibujo sobre las estadísticas.
        left=max(1,(cols-37)//2)
        content=block(cols-left-1,items)
        if budget>=len(content)+12:content+=["",dots]
        ih=min(12,budget-len(content)-1,int((cols-4)/ratio))
        iw=round(ih*ratio);x=(cols-iw)//2
        content=[""]*(ih+1)+content
    else:
        # Un recuadro pequeño con Fuji junto a los datos más útiles.
        ih=min(8,budget,max(3,int((cols-17)/ratio)))
        iw=min(round(ih*ratio),cols-16)
        x=1;left=iw+3;space=cols-left-1
        vals=dict(items)
        content=[heading(space),ink(97,cut(vals["Sistema"],space)),ink(96,cut(vals["Escritorio"],space))]
        if ih>=4:content.append(ink(94,cut(vals["Terminal"],space)))
        if ih>=5:content.append(ink(37,cut("RAM "+vals["Memoria"],space)))
        if ih>=6:content.append(ink(37,cut(vals["GPU"],space)))
        if ih>=7:content.append(ink(37,cut(vals.get("Batería",vals["Disco"]),space)))
        if ih>=8:content.append(dots if space>=16 else pink("✿"))
    # El dibujo ocupa celdas de texto. Al limpiar, redimensionar o desplazar la
    # terminal, Kitty actualiza las mismas filas que contienen el saludo.
    # https://sw.kovidgoyal.net/kitty/graphics-protocol/#unicode-placeholders
    marks=tuple(map(chr,(0x305,0x30d,0x30e,0x310,0x312,0x33d,0x33e,0x33f,
                          0x346,0x34a,0x34b,0x34c,0x350,0x351,0x352,0x357,
                          0x35b,*range(0x363,0x370),*range(0x483,0x488),0x592)))
    image_id=int.from_bytes(os.urandom(3),"big") or 1
    rgb=f"{image_id>>16};{(image_id>>8)&255};{image_id&255}"
    picture=(ROOT/"Fuji.png").is_file() and max(iw,ih)<=len(marks) and sys.stdout.encoding.lower() in ("utf-8","utf8")
    out="\r\n" if rows>=len(content)+4 else "\r"
    if picture:
        out+=f"\033_Ga=T,t=f,f=100,q=2,U=1,C=1,i={image_id},c={iw},r={ih};{path}\033\\"
    for i,s in enumerate(content):
        if picture and top<=i<top+ih:
            cells="".join("\U0010eeee"+marks[i-top]+marks[col] for col in range(iw))
            out+=" "*x+ink("38;2;"+rgb,cells)
            if s:out+=" "*max(0,left-x-iw)+s
        elif s:
            out+=" "*left+s
        out+="\r\n"
    return out+("\r\n" if rows>=len(content)+4 else "")
def dimensions():
    import time
    def read():return struct.unpack("HHHH",fcntl.ioctl(1,termios.TIOCGWINSZ,b"\0"*8))
    prev=read()
    if prev[0]>=17 and prev[1]>=60:return prev
    # Hyprland puede cambiar el tamaño inicial mientras organiza el mosaico.
    for i in range(6):
        time.sleep(.035)
        new=read()
        if new==prev and ((new[0]>=17 and new[1]>=60) or (i>=3 and new[0] and new[1])):return new
        prev=new
    return prev
def main():
    if not sys.stdout.isatty() or not os.getenv("KITTY_WINDOW_ID") or os.getenv("TMUX") or os.getenv("STY"):return
    try:
        r,c,w,h=dimensions()
        if not r or not c:return
        shell=Path(sys.argv[1] if len(sys.argv)>1 else os.getenv("SHELL","bash")).name
        sys.stdout.write(render(c,r,w/c if w else 10,h/r if h else 20,facts(shell)))
    except (OSError,KeyError,ValueError,ZeroDivisionError):return
if __name__=="__main__":main()
