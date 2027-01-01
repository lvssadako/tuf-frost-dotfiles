"""Two real headless Vulkan swapchains, no desktop or games needed."""
import os,sys,tempfile,subprocess as sp,time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'modules/lucid/.config/quickshell/frosthud'))
import metrics
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp)
    os.environ['HOME']=tmp
    for k in ('DISPLAY','WAYLAND_DISPLAY','XDG_CACHE_HOME','HYPRLAND_INSTANCE_SIGNATURE'):
        os.environ.pop(k,None)
    (home/'.config/hypr').mkdir(parents=True)
    (home/'.config/hypr/hyprland.lua').touch()
    apps=[home/'.var/app'/name for name in metrics.APPS[:2]]
    for a in apps:
        (a/'cache').mkdir(parents=True)
        (a/'data').mkdir()
    sp.run(['python3',root/'scripts/package-hud.py',home/'hud.zip'],check=True)
    sp.run(['python3',home/'hud.zip','--instalar','--sin-recargar'],check=True)
    sp.run(['gcc','-std=c11','-D_DEFAULT_SOURCE',root/'tests/present.c','-l:libvulkan.so.1','-o',home/'present'],check=True)
    procs=[]
    try:
        for a,delay in zip(apps,[16000,7500]):
            env=dict(os.environ,XDG_DATA_HOME=str(a/'data'),XDG_CACHE_HOME=str(a/'cache'),
                     VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.x86_64.json')
            procs.append(sp.Popen([home/'present','500',str(delay)],env=env))
        time.sleep(2.2)
        for p in procs+procs[:1]:
            row=metrics.frames(metrics.cache_dirs(),focused=p.pid)
            print({k:v for k,v in row.items() if k!='graph'})
            assert row['framePid']==p.pid and row['fps']>0 and row['ms']>0
        assert not metrics.frames(metrics.cache_dirs(),focused=999999)
        assert all(p.wait(timeout=13)==0 for p in procs)
        assert metrics.frames(metrics.cache_dirs())=={}
        print('PASS steam / heroic / steam / ambiguous / exit')
    finally:
        for p in procs:
            if p.poll() is None:p.terminate()
