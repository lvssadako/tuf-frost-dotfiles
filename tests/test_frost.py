import hashlib
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = '.local/share/tuf-kasane-teto'
WALLS = 'Pictures/wallpapers/tuf-kasane-teto'

class Deployment(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='frost test ')
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.env = dict(os.environ, HOME=str(self.home), PATH=str(self.home) + ':' + os.environ['PATH'])

    def call(self,*args,fail=False):
        p = subprocess.run(args, env=self.env, cwd=ROOT, text=True, capture_output=True)
        self.assertEqual(p.returncode!=0,fail,p.stdout+p.stderr)
        return p.stdout

    def file(self,name,text):
        f=self.home/name
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_text(text)
        return f

    def test_roundtrip(self):
        pref=self.file('.config/spotifast/settings.json','{"language":"es","custom_theme":"test","volume":0.4}')
        rf=self.file('.config/rustyfiles/settings.toml','theme = "dark"\n[extra]\nflag = true\n')
        orig = pref.read_bytes()
        self.call('./frost','plan')
        self.assertFalse((self.home/'.local').exists())
        self.call('./frost','install')
        backup=next((self.home/'.local/state/tuf-dotfiles').iterdir())
        self.assertEqual(json.loads(pref.read_bytes())['volume'],0.4)
        self.assertIn('flag = true',rf.read_text())
        self.assertIn('Archivos por cambiar: 0', self.call('./frost','plan'))
        self.call('./frost','install')
        self.assertEqual(len(list(backup.parent.iterdir())),1)
        for rel in (ROOT/'files.txt').read_text().splitlines():
            file = self.home/Path(*Path(rel).parts[2:])
            self.assertNotIn(b'@@HOME@@',file.read_bytes())
        panel=self.home/'.config/quickshell/lucidbar/System.qml'
        self.assertIn('FrostDualCenter.qml',panel.read_text())
        saved=pref.read_bytes()
        pref.write_bytes(saved+b' ')
        self.call('./frost','restore',backup.name,fail=True)
        self.assertTrue(panel.is_file())
        pref.write_bytes(saved)
        self.call('./frost','restore',backup.name)
        self.assertFalse(panel.exists())
        self.assertEqual(orig,pref.read_bytes())
        self.assertTrue(rf.read_text().startswith('theme = "dark"'))

    def test_link(self):
        (self.home/'.config').symlink_to(self.home)
        self.call('./frost','install','kitty',fail=True)
        self.assertFalse((self.home/'kitty').exists())

    def test_selector(self):
        self.call('./frost','install','teto','spotifast')
        self.file('awww','#!/bin/sh\nexit 0\n').chmod(0o700)
        self.env['PATH']=str(self.home)
        pic=self.file('default.png','sample')
        for k,v in {'current_theme':'matugen','current_mode':'dark','current_wallpaper':str(pic),
                    'current_live_wallpaper':'','quickshell/matugen.json':'{}'}.items():
            self.file('.cache/'+k,v)
        def teto(k):
            return json.loads(self.call('/usr/bin/python3',self.home/APP/'teto.py',k))
        def sync(name):
            path=self.home/'.config/spotifast/themes'
            self.call('/usr/bin/python3',self.home/'.local/share/tuf-spotifast/seguir.py',path)
            self.assertEqual((path/'Frost Auto.json').read_bytes(),(path/(name+'.json')).read_bytes())
        rows=json.loads((self.home/APP/'fondos.json').read_text())
        self.assertEqual(len(rows),16)
        available=[i for i,row in enumerate(rows) if (self.home/WALLS/row['file']).exists()]
        self.assertIn(len(available),(9,16))
        for index in available:
            self.assertEqual(teto('next')['current'],index)
            self.assertEqual(bool((self.home/'.cache/current_live_wallpaper').read_text().splitlines()[0]),4<=index<=7)
        for n in range(3):
            self.assertEqual(teto("next")["current"],5000000+n)
        self.assertEqual(teto('next')['current'],0)
        sync('Teto Carmesí')
        self.assertFalse(teto('off')['active'])
        sync('Fuji Glacial')
        self.assertEqual((self.home/'.cache/current_wallpaper').read_text(),str(pic))

    def test_sources(self):
        m=json.loads((ROOT/'spotifast/manifest.json').read_text())
        for key,item in m.items():
            if key.startswith('src/'):
                self.assertEqual(hashlib.sha256((ROOT/'spotifast/source'/key).read_bytes()).hexdigest(),item['after'])

if __name__=='__main__':
    unittest.main()
