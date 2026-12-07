import json
from pathlib import Path
import sys
import tempfile
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from calibrate_pocket_volume import adjust,apply_catalog

class VolumeCalibrationTests(unittest.TestCase):
    def pcm(self,amplitude):
        return np.rint(np.sin(np.arange(24000)*.12)*amplitude*32767).astype('<i2').tobytes()
    def test_preserves_in_range(self):
        gain,before,after,status=adjust(self.pcm(.15),1)
        self.assertEqual(gain,1);self.assertEqual(status,'unchanged')
    def test_loud_and_quiet_reach_target(self):
        for amplitude in (.6,.07):
            gain,before,after,status=adjust(self.pcm(amplitude),1)
            self.assertEqual(status,'adjusted');self.assertAlmostEqual(after['rms_dbfs'],-19.5,places=2)
    def test_limit_is_reported(self):
        gain,before,after,status=adjust(self.pcm(.001),1)
        self.assertEqual(status,'gain-limit');self.assertLessEqual(gain,3)
    def test_silent_is_rejected(self):
        with self.assertRaises(ValueError):adjust(self.pcm(0),1)
    def test_concurrent_edit_not_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'catalog.json';path.write_bytes(b'edited')
            with self.assertRaises(RuntimeError):apply_catalog(path,b'original',{},Path(folder)/'backup.json')
            self.assertEqual(path.read_bytes(),b'edited')
    def test_backup_and_volume_only_edit(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'catalog.json';original=b'{"voice":{"speed":1.2,"volume":1}}';path.write_bytes(original)
            doc=json.loads(original);doc['voice']['volume']=.7;backup=Path(folder)/'backup.json'
            apply_catalog(path,original,doc,backup)
            self.assertEqual(backup.read_bytes(),original);self.assertEqual(json.loads(path.read_bytes()),doc)
