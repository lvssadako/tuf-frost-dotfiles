"""Deterministic checks for the HUD calculator, stream format and shortcut."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
HUD=ROOT/'modules/lucid/.config/quickshell/frosthud'

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    result=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result

metrics=module('metrics',HUD/'metrics.py')
toggle=module('toggle',HUD/'toggle.py')
installer=module('installer',ROOT/'scripts/install-hud.py')


class Readings(unittest.TestCase):
    def test_frametime_and_low(self):
        times=[10_000_000*i for i in range(102)]
        times[-1]+=30_000_000
        row=metrics.summarize(times,times[-1])
        self.assertEqual(row['low'],40) # media de 10 y 40 ms
        self.assertEqual(row['graph'][-1],40)
        self.assertEqual(row['ms'],10.3)
        self.assertEqual(row['fps'],97)
        self.assertEqual(metrics.summarize(times,times[-1]+metrics.SECOND),{})
        times += [3_000_000_000,3_020_000_000]
        self.assertIsNone(metrics.summarize(times,times[-1])['low'])
        self.assertEqual(metrics.summarize(times,times[-1])['fps'],50)

    def test_ring_wrap_and_focus(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            now=80_000_000_000
            path=base/'tuf-frost-frames-54-test01'
            path.write_bytes(b'truncated')
            self.assertEqual(metrics.frames([base],now),{})
            for pid,interval in [(54,10_000_000),(55,5_000_000)]:
                expected=[now-j*interval for j in reversed(range(4096))]
                file=base/f'tuf-frost-frames-{pid}-test01'
                file.write_bytes(metrics.CLOCK.pack(4099,*(expected[-3:]+expected[:-3])))
                self.assertEqual(metrics.read_samples(file),expected)
            self.assertEqual(metrics.frames([base],now)['fps'],200)
            self.assertEqual(metrics.frames([base],now,54)['fps'],100)
            self.assertEqual(metrics.frames([base],now+metrics.SECOND),{})

    def test_cpu(self):
        self.assertIsNone(metrics.cpu_load(None,(400,220)))
        self.assertEqual(metrics.cpu_load((100,70),(200,150)),20)

    def test_bind(self):
        block='-- >>> TUF Frost Performance\nhl.bind("ALT + R", action)\n-- <<< TUF Frost Performance\n'
        v=installer.shortcut('hl.bind("CTRL + ALT + R",other)',block)
        self.assertEqual(v,installer.shortcut(v,block))
        with self.assertRaises(ValueError):
            installer.shortcut('hl.bind("Alt + r",other)',block)

    @patch.object(toggle.os,'execlp')
    @patch.object(toggle.subprocess,'run')
    def test_toggle(self,ipc,launch):
        ipc.return_value=subprocess.CompletedProcess([],1)
        toggle.toggle()
        launch.assert_called_once()
        ipc.return_value=subprocess.CompletedProcess([],0)
        toggle.toggle()
        self.assertEqual(launch.call_count,1)
        self.assertEqual(ipc.call_args.args[0][-2:],['frostHud','close'])

class GameFocus(unittest.TestCase):
    def test_flatpak_namespaces(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            p=root/'8262'
            p.mkdir()
            (p/'status').write_text("NSpid: 8262 471 35\n")
            (p/'cgroup').write_text('0::/app-flatpak-com.valvesoftware.Steam-1.scope')
            ids,app=metrics.focus_ids(8262,root)
            self.assertEqual(ids,(8262,471,35))
            now=12*metrics.SECOND
            dirs=[]
            for group,interval in zip(metrics.APPS[:2],(16_666_667,8_333_333)):
                directory=root/'.var/app'/group/'cache'
                directory.mkdir(parents=True)
                dirs.append(directory)
                data=[now-j*interval for j in reversed(range(120))]
                (directory/'tuf-frost-frames-35-test01').write_bytes(metrics.CLOCK.pack(120,*data,*([0]*3976)))
            self.assertEqual(metrics.frames(dirs,now,ids,app)['fps'],60)
            self.assertEqual(metrics.frames(dirs,now,ids,metrics.APPS[1])['fps'],120)
            self.assertFalse(metrics.frames(dirs,now,123456))
