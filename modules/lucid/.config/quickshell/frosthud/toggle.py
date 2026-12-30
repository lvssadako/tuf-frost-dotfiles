"""Alt+R: una instancia dedicada. El segundo toque libera el HUD y el lector."""
from pathlib import Path
import os
import subprocess

def toggle():
    path = str(Path(__file__).resolve().with_name("shell.qml"))
    try:
        ipc=subprocess.run(["qs","ipc","-p",path,"call","--","frostHud","close"],
                           stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=2)
    except subprocess.TimeoutExpired:
        return
    if ipc.returncode:
        os.execlp("qs","qs","-n","-p",path)

if __name__=="__main__":
    toggle()
