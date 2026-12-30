"""Offline Steam and Heroic fixtures. No user files, running Steam client or network required."""
import importlib.util
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location("games",ROOT/"modules/lucid/.config/quickshell/frostgames/steam.py")
games=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(games)


class Library(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base=Path(folder.name)
        self.root=self.base/'Steam'
        self.disk=self.base/'External drive/SteamLibrary'
        self.user=self.root/'userdata/22'
        env=patch.dict(os.environ,{'HOME':str(self.base),'XDG_STATE_HOME':str(self.base/'state')})
        env.start()
        self.addCleanup(env.stop)
        roots=patch.dict(games.reader,{'find_root':lambda:(str(self.root),True)})
        roots.start()
        self.addCleanup(roots.stop)
        self.write(self.root/'config/loginusers.vdf','"users" { "4294967318" { "MostRecent" "1" } }')
        self.write(self.root/'steamapps/libraryfolders.vdf',f'"libraryfolders" {{ "1" {{ "path" "{self.disk}" "apps" {{ "33" "9000" }} }} }}')
        self.manifest(self.root,11,"Test game")
        self.manifest(self.root,12,"Proton 10")
        self.manifest(self.root,13,"Partial",2)
        self.write(self.user/'config/localconfig.vdf','"UserLocalConfigStore" {"Software" {"Valve" {"Steam" {"Apps" {"11" {"Playtime" "83" "LastPlayed" "120"}}}}}}')
        self.write(self.root/'userdata/17/config/localconfig.vdf','"UserLocalConfigStore" {"Software" {"Valve" {"Steam" {"Apps" {"11" {"Playtime" "99"}}}}}}')
        self.write(self.user/'config/librarycache/11.json',json.dumps([['achievements',{'data':{'nTotal':8,'nAchieved':3}}]]))
        self.write(self.root/'appcache/appinfo/appinfo_01.vdf','invalid')

    @staticmethod
    def write(path,value):
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(value)

    def manifest(self,root,appid,name,flags=4):
        self.write(root/f'steamapps/appmanifest_{appid}.acf',f'"AppState" {{ "appid" "{appid}" "name" "{name}" "StateFlags" "{flags}" "SizeOnDisk" "3000" }}')

    def heroic_fixture(self):
        heroic=self.base/'.var/app/com.heroicgameslauncher.hgl/config/heroic'
        path=self.base/'Heroic/Test game'
        self.write(path/'epic/Game.exe','')
        self.write(heroic/'store_cache/legendary_library.json',json.dumps({'library':[
            {'app_name':'11','title':'Epic game','runner':'legendary','art_square':'https://example.test/p.jpg'},
            {'app_name':'expansion','title':'Expansion','install':{'is_dlc':True}},
            {'app_name':'injected&arg=test','title':'Bad ID'},
            {'app_name':'other','title':'Not installed'}]}))
        self.write(heroic/'legendaryConfig/legendary/installed.json',json.dumps({
            '11':{'title':'Epic game','install_path':str(path),'executable':'epic/Game.exe','install_size':400}}))
        self.write(heroic/'store/timestamp.json',json.dumps({'11':{'lastPlayed':'2026-10-01T10:01:00Z','totalPlayed':23}}))
        return heroic,path

    def test_heroic_with_steam(self):
        heroic,path=self.heroic_fixture()
        data=games.scan([])
        self.assertEqual(len(data['games']),4)
        first=data['games'][0]
        self.assertEqual((first['id'],first['playtime'],first['size']),('epic:11',23,400))
        self.assertEqual({g['id'] for g in games.scan(['widget'])['games']},{'11','epic:11'})
        games.scan(['favorite','epic:11'])
        games.scan(['shelf','epic:11','Arcade'])
        ids={g['id']:g for g in games.scan([])['games']}
        self.assertTrue(ids['epic:11']['favorite'])
        self.assertEqual(ids['epic:11']['shelf'],'Arcade')
        self.assertFalse(ids['11'].get('favorite'))
        (path/'epic/Game.exe').unlink()
        self.assertFalse(games.scan([])['games'][0]['installed'])
        self.write(heroic/'store_cache/legendary_library.json','{')
        self.assertEqual(len(games.scan([])['games']),3)

    @patch.object(games.subprocess,'Popen')
    def test_heroic_without_steam(self,spawn):
        self.heroic_fixture()
        with patch.dict(games.reader,{'find_root':lambda:(None,False)}):
            self.assertEqual(len(games.scan([])['games']),2)
            for op,game in [('play','epic:other'),('play','epic:11&arg=bad'),('install','epic:11')]:
                with self.assertRaises(ValueError):
                    games.scan([op,game])
            spawn.assert_not_called()
            games.scan(['play','epic:11'])
            self.assertEqual(spawn.call_args.args[0],['flatpak','run','com.heroicgameslauncher.hgl',
                'heroic://launch?appName=11&runner=legendary'])
            games.scan(['install','epic:other'])
            self.assertEqual(spawn.call_args.args[0][-1],'heroic://launch?appName=other&runner=legendary')
            games.scan(['open','epic:11'])
            self.assertEqual(spawn.call_args.args[0],['flatpak','run','com.heroicgameslauncher.hgl'])

    def test_disk_and_account(self):
        data=games.scan([])
        self.assertEqual(data['missing'],['External drive'])
        first,other=data['games']
        self.assertEqual((first['id'],first['playtime'],first['achievements']['done']),('11',83,3))
        self.assertEqual((other['id'],other['installed'],other['size']),('33',False,9000))
        self.manifest(self.disk,33,"Installed")
        self.assertTrue(games.scan([])['games'][1]['installed'])
        self.assertEqual(len(games.scan(['widget'])['games']),2)

    def test_prefs(self):
        for args in (['favorite','11'],['pending','11'],['shelf','11','JRPG']):
            games.scan(args)
        item=games.scan([])['games'][0]
        self.assertTrue(item['favorite'] and item['pending'])
        self.assertEqual(item['shelf'],'JRPG')
        self.assertEqual(games.preferences(self.root/'userdata/17',()),{})

    @patch.object(games.subprocess,'Popen')
    def test_actions(self,spawn):
        for args in (['play','33'],['install','33'],['play','11;bad'],['install','11']):
            with self.assertRaises(ValueError):
                games.scan(args)
        spawn.assert_not_called()
        games.scan(['play','11'])
        self.assertEqual(spawn.call_args.args[0],['flatpak','run',games.APP,'steam://rungameid/11'])
        with patch.dict(games.reader,{'find_root':lambda:(str(self.root),False)}),patch.object(games.shutil,'which',return_value='/usr/bin/steam'):
            games.scan(['play','11'])
            self.assertEqual(spawn.call_args.args[0],['steam','steam://rungameid/11'])

    def test_usb_mount_only_after_request(self):
        part=dict(path='/dev/sdz1',type='part',label='External drive',fstype='btrfs',mountpoint=None)
        disk=dict(tran='usb',children=[part])
        def simulate(command,**kw):
            if command[0]=='lsblk':
                return games.subprocess.CompletedProcess(command,0,json.dumps(dict(blockdevices=[disk])))
            self.assertEqual(command,['udisksctl','mount','--block-device','/dev/sdz1'])
            self.manifest(self.disk,33,"Mounted game")
        with patch.object(games.shutil,'which',return_value='/usr/bin/udisksctl'),patch.object(games.subprocess,'run',side_effect=simulate) as run:
            self.assertEqual(games.scan([])['mountable'],['External drive'])
            self.assertEqual(run.call_count,1)
            with self.assertRaises(ValueError):
                games.scan(['mount','unrelated'])
            disk['children'].append(part)
            self.assertEqual(games.scan([])['mountable'],[])
            disk['children'].pop()
            disk['tran']='sata'
            self.assertEqual(games.scan([])['mountable'],[])
            disk['tran']='usb'
            self.assertEqual(games.scan(['mount','External drive'])['missing'],[])
            self.assertEqual(len([c for c in run.call_args_list if c.args[0][0]=='udisksctl']),1)

    def test_package_cache(self):
        (self.root/'appcache/packageinfo.vdf').write_bytes(b'\0appids\0\x020\0'+struct.pack('<I',44)+b'\x08')
        (self.root/'appcache/librarycache/44').mkdir(parents=True)
        with patch.object(games,'metadata',return_value={'44':dict(name='Cache',type='Game')}):
            extra=next(g for g in games.scan([])['games'] if g['cached'])
            self.assertEqual(extra['id'],'44')
            with self.assertRaises(ValueError):
                games.scan(['install','44'])


if __name__=='__main__':
    unittest.main()
