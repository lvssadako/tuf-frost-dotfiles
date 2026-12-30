#!/usr/bin/env python3
"""One QuickShell window per login. Reuse it when Lucid requests a game."""
import os
import re
import subprocess
import sys
from pathlib import Path

if __name__ == '__main__':
    shell = str(Path(__file__).resolve().with_name('shell.qml'))
    appid = sys.argv[1] if len(sys.argv) == 2 and re.fullmatch('(?:[0-9]{1,10}|epic:[a-zA-Z0-9][a-zA-Z0-9._-]{0,159})',sys.argv[1]) else '0'
    try:
        call = subprocess.run(['qs','ipc','-p',shell,'call','--','frostGames','openGame',appid],
                              stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=2)
        if call.returncode == 0:
            sys.exit(0)
    except subprocess.TimeoutExpired:
        pass
    os.environ['FROST_GAME_ID'] = appid
    os.execlp('qs','qs','-n','-p',shell)
