"""Local-only playback. The remote catalogue is fetched explicitly."""
import json
import re
import subprocess
import tempfile
from pathlib import Path

APP = Path(__file__).resolve().parent
STORE = Path.home()/'.local/share/tuf-frost/mode-live'
REMOTE = json.loads((APP/'live.json').read_text())
LANDSCAPES = ('Torii', 'City lights', 'Lighthouse')


def entries(key, folder):
    legacy = json.loads((APP/'fondos.json').read_text()) if key == 'teto' else []
    for i, title in enumerate(LANDSCAPES):
        base = APP/'ambient'/f'{key}-{i}'
        if base.with_suffix('.mp4').is_file() and base.with_suffix('.jpg').is_file():
            yield dict(n=5000000+i,name=base.name,title=title,web=False,live=True,archive=False,
                       video=str(base.with_suffix('.mp4')),still=str(base.with_suffix('.jpg')))
    for i, item in enumerate(REMOTE[key]):
        ident = int(item['download'].rsplit('/',1)[1])
        base = STORE/str(ident)
        video,still = base.with_suffix('.mp4'),base.with_suffix('.jpg')
        if legacy and i < 4:
            old = folder/legacy[i+4]['file']
            frame = APP/'frames'/f'{i+5}.jpg'
            if old.is_file() and frame.is_file():
                video,still = old,frame
        ready = video.is_file() and still.is_file()
        yield dict(n=6000000+ident, name='live-'+str(ident), title=item['title'], web=True,
                   live=True, archive=False, video=str(video), still=str(still), ready=ready,
                   credit='MotionBGs', source=item['source'], download=item['download'])


def fetch(row):
    if row.get('ready',True):
        return
    url=row['download']
    if not re.fullmatch(r'https://motionbgs\.com/dl/hd/[0-9]+',url):
        raise ValueError('Invalid video URL')
    STORE.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=STORE) as tmp:
        video,cover=Path(tmp)/'play.mp4',Path(tmp)/'still.jpg'
        subprocess.run(['curl','-q','-fsSL','--proto','=https','--proto-redir','=https',
                        '--max-redirs','4','--max-time','75','--max-filesize','120000000',
                        '-e',row['source'],'-o',str(video),url],check=True,timeout=80)
        with video.open('rb') as f:
            if f.read(8)[4:]!=b'ftyp':
                raise ValueError('The site did not return an MP4.')
        info=json.loads(subprocess.check_output(['ffprobe','-v','error','-protocol_whitelist','file',
             '-f','mov','-select_streams','v:0','-show_entries','stream=width,height,codec_name:format=duration',
             '-of','json',str(video)],timeout=12))
        stream=next(iter(info.get('streams',[])),{})
        if (not 1920 <= stream.get('width',0) <= 4096 or not 1080 <= stream.get('height',0) <= 2400
                or not 0 < float(info.get('format',{}).get('duration',0)) <= 600):
            raise ValueError('Expected a Full HD video.')
        subprocess.run(['ffmpeg','-nostdin','-v','error','-protocol_whitelist','file','-f','mov',
                        '-i',str(video),'-an','-frames:v','1','-q:v','2',str(cover)],check=True,timeout=20)
        if not cover.is_file():
            raise ValueError('Video cannot be decoded')
        cover.replace(row['still'])
        video.replace(row['video'])
        row['ready']=True


def sync(folder, key=None):
    missing=0
    for k in ([key] if key else REMOTE):
        for row in entries(k,folder(k)):
            if not row.get('ready',True):
                try:
                    fetch(row)
                    print(k,row['title'],flush=True)
                except (ValueError,OSError,subprocess.SubprocessError) as err:
                    missing+=1
                    print(row['source'],err,flush=True)
    print('Pending downloads:',missing)
    return int(bool(missing))
