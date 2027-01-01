"""Run these tests with a temporary home. No network or live desktop needed."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Modes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.app = self.home / '.local/share/tuf-kasane-teto'
        self.env = dict(os.environ, HOME=tmp.name, PATH=tmp.name + ':/usr/bin')
        self.cache = self.home/'.cache'
        (self.cache/'quickshell').mkdir(parents=True)
        self.original = dict(current_theme='matugen', current_mode='light',
                             current_wallpaper=str(self.home/'base.jpg'), current_live_wallpaper='')
        self.original['quickshell/matugen.json'] = '{"primary":"#ffffff"}'
        (self.home/'base.jpg').touch()
        for key, value in self.original.items():
            (self.cache/key).write_text(value)
        self.awww = self.home/'awww'
        self.awww.write_text('#!/bin/sh\nexit 0\n')
        self.awww.chmod(0o700)
        subprocess.run(['./frost','install','teto'], cwd=ROOT, env=self.env,
                       check=True, stdout=subprocess.PIPE)

    def apply(self, name, expect_error=False):
        p = subprocess.run([sys.executable, self.app/'teto.py', name], env=self.env,
                           capture_output=True, text=True)
        self.assertEqual(bool(p.returncode), expect_error, p.stderr)
        if not expect_error:
            return json.loads(p.stdout)

    def test_modes_restore_and_failure(self):
        colors = set()
        for name in ['miku', 'asuka', 'rei', 'teto']:
            self.assertEqual(self.apply(name)['mode'], name)
            colors.add(json.loads((self.cache/'quickshell/matugen.json').read_text())['primary'])
        self.assertEqual(len(colors), 4)
        self.apply('miku:miku-2.webp')
        self.apply('teto')
        self.apply('miku')
        self.assertTrue((self.cache/'current_wallpaper').read_text().endswith('miku-2.webp'))
        self.awww.write_text('#!/bin/sh\n[ "$1" = query ]\n')
        self.apply('asuka', True)
        self.assertEqual(self.apply('status')['mode'], 'miku')
        self.awww.write_text('#!/bin/sh\nexit 0\n')
        self.assertFalse(self.apply('off')['active'])
        for key, value in self.original.items():
            self.assertEqual((self.cache/key).read_text(), value)

    def test_catalog(self):
        web = json.loads((self.app/'web.json').read_text())
        self.assertEqual(set(web), {'teto','miku','asuka','rei'})
        cache = self.home/'.local/share/tuf-frost/mode-art'
        cache.mkdir(parents=True)
        for items in web.values():
            for item in items:
                (cache/(str(item['id'])+'.jpg')).touch()
        self.assertEqual(len(list(cache.iterdir())), 48)
        output = subprocess.check_output([sys.executable, '-c',
            'import teto,json; print(json.dumps(teto.gui_data()))'], env=self.env, cwd=self.app)
        for mode in json.loads(output)['profiles']:
            rows = [r for r in mode['items'] if not r['archive'] and not r['live']]
            self.assertEqual(len(rows), 15)
            self.assertEqual(sum(r['web'] for r in rows), 12)
            self.assertEqual(len({r['n'] for r in rows}), 15)
            for i in [0, 5, 10]:
                self.assertEqual(sum(r['web'] for r in rows[i:i+5]), 4)
            row = rows[-1]
            self.assertEqual(self.apply(mode['key']+':'+row['name'])['current'], row['n'])

    def test_nagi(self):
        state = self.home/'.local/state/tuf-frost/nagi-1'
        state.mkdir(parents=True)
        (state/'session.json').write_text('{}')
        (self.cache/'current_theme').write_text('tuf-nagi')
        backup = self.home/'.local/state/tuf-kasane-teto/anterior.json'
        backup.parent.mkdir(exist_ok=True)
        backup.write_text(json.dumps(self.original))
        self.apply('rei')
        self.apply('asuka')
        self.apply('off')
        self.assertEqual((self.cache/'current_theme').read_text(), 'tuf-nagi')
        self.assertEqual(json.loads(backup.read_text()), self.original)

    def test_videos(self):
        remote=json.loads((self.app/'live.json').read_text())
        self.assertEqual(len({r['download'] for items in remote.values() for r in items}),48)
        for k,items in remote.items():
            self.assertEqual(len(items),12)
            folder=self.app/'ambient'
            folder.mkdir(exist_ok=True)
            for i in range(3):
                for suffix in ['.mp4','.jpg']:
                    (folder/(k+'-'+str(i)+suffix)).touch()
            self.assertEqual(self.apply(k+':'+k+'-1')['current'],5000001)
            self.assertTrue((self.cache/'current_live_wallpaper').read_text().startswith(str(folder/(k+'-1.mp4'))))
            self.apply('off')
            self.assertEqual((self.cache/'current_live_wallpaper').read_text(),'')
        result=subprocess.check_output([sys.executable,'-c','import teto,json;print(json.dumps(teto.gui_data()))'],cwd=self.app,env=self.env)
        for p in json.loads(result)['profiles']:
            rows=[row for row in p['items'] if row['live'] and not row['archive']]
            self.assertEqual(len(rows),15)
            self.assertEqual(sum(row['web'] for row in rows),12)
