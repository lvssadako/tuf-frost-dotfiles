"""Run from the repository with kitty +runpy 'exec(open("tests/kitty_fuji.py").read(), {})'."""
import os
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory

temp=TemporaryDirectory()
os.environ['XDG_CACHE_HOME']=temp.name
from kitty import fast_data_types as f
from kitty.options.types import defaults
f.set_options(defaults)
fuji=runpy.run_path('modules/kitty/.config/kitty/tuf-fuji/fuji.py')
details=('usuario','equipo',[(k,'dato') for k in ('Sistema','Kernel','Escritorio','Terminal','CPU','GPU','Memoria','Disco','Batería')])


def send(screen,data):
    buf=screen.test_create_write_buffer()
    buf[:len(data)]=data
    screen.test_commit_write_buffer(buf,data)
    screen.test_parse_written_data()


def layers(screen):
    screen.update_only_line_graphics_data()
    return screen.grman.update_layers(0,-1.,1.,.01,.02,screen.columns,screen.lines,10,20)


for cols,rows in [(185,44),(94,27),(48,33),(32,12),(25,7)]:
    output=fuji['render'](cols,rows,10,20,details).encode()
    for sequence in (b'\x1b[H\x1b[2J', b'\x1b[H\x1b[J', b'\x1b[H'+b'\x1b[Kline\r\n'*(rows-1),
                     b'\x1b[H'+(b'x'*(cols-1)+b'\r\n')*(rows-1), b'\r\n'*rows):
        screen=f.Screen(None,rows,cols,100,10,20)
        send(screen,output)
        assert layers(screen), (cols,rows,'missing picture')
        assert screen.cursor.x==0 and screen.cursor.y<rows-1
        send(screen,sequence+b'prompt')
        assert not layers(screen), (cols,rows,'overlay')
        assert str(screen.line(screen.cursor.y)).startswith('prompt')
    print(cols,rows,'OK')
temp.cleanup()
