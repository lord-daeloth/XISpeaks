import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/p) for p in ('npc_director','companion')]
from engine import Director
import registry
from service import DEFAULTS
from voice_catalog import normalize

class DirectorTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.keys=['am_one','af_two','am_three'];self.patches=[patch.object(registry,'VOICES',self.keys),patch.object(registry,'BLENDING_ENABLED',False)]
        for p in self.patches:p.start()
        self.catalog={k:normalize(k,dict(model=k+'.safetensors',gender=k[1],automatic=True,npc_types={'elvaan':True})) for k in self.keys}
        d=self.d=Director.__new__(Director);d.catalog=self.catalog;d.catalog_path=self.root/'catalog.json';d.catalog_path.write_text('{}');d.catalog_stamp=d.catalog_path.stat().st_mtime_ns
        d.registry=registry.Registry(self.root/'npcs.sqlite3',dict(DEFAULTS,voices={},random_tuning=False,voice_catalog=self.catalog,voice_pool=self.keys))
        d.references={'halver':dict(name='Halver')};d.associations={};d.notes={};d.notes_path=self.root/'notes.json';d.backend=None
    def tearDown(self):
        self.d.close()
        for p in reversed(self.patches):p.stop()
        self.temp.cleanup()
    def test_browsing_does_not_create_encounter_or_assignment(self):
        s=self.d.snapshot('halver');self.assertEqual(s['current']['encounters'],0)
        self.assertIsNone(self.d.registry.db.execute("SELECT * FROM npcs WHERE key='halver'").fetchone())
    def test_save_volume_and_tuning_match_playback(self):
        s=self.d.snapshot('halver');draft=dict(s['draft'],voice='am_one',volume=.6,speed=.9,pitch=-1.)
        self.d.save('halver',s['version'],draft)
        p=self.d.registry.playback('Halver');self.assertEqual(p['volume'],.6);self.assertEqual(p['pitch'],-1.);self.assertEqual(p['speed'],.9)
        self.assertEqual(self.d.row('halver')['encounters'],0)
    def test_stale_edits_rejected(self):
        s=self.d.snapshot('halver');self.d.registry.encounter('Halver');self.d.registry.edit('halver','voice','am_three')
        with self.assertRaisesRegex(ValueError,'changed elsewhere'):self.d.save('halver',s['version'],dict(s['draft'],voice='am_one'))
        self.assertEqual(self.d.row('halver')['manual_voice'],'am_three')
    def test_approve_locks_automatic_without_manual_assignment(self):
        s=self.d.snapshot('halver');self.d.save('halver',s['version'],s['draft'],'approve')
        row=self.d.row('halver');self.assertIsNone(row['manual_voice']);self.assertIsNotNone(row['approval'])
        self.assertEqual(self.d.snapshot('halver')['current']['review_status'],'approved')
    def test_random_does_not_save_and_respects_preference(self):
        s=self.d.snapshot('halver');draft=dict(s['draft'],preference='masculine')
        self.assertTrue(self.d.random_voice(draft,True).startswith('am_'));self.assertIsNone(self.d.row('halver')['manual_voice'])
    def test_reset_removes_volume_and_approval(self):
        s=self.d.snapshot('halver');s=self.d.save('halver',s['version'],dict(s['draft'],volume=.6))
        self.d.save('halver',s['version'],s['draft'],'reset');current=self.d.snapshot('halver')['current']
        self.assertEqual(current['volume'],1);self.assertIsNone(current['manual_voice']);self.assertIsNone(current['approval'])
    def test_log_import_only_accepts_known_speaker_and_deduplicates(self):
        f=self.root/'sample.txt';f.write_text('[21:53:45] Halver : Welcome back.\n[2]<Player> no\nHalver: Welcome back.\nUnknown: no')
        self.assertEqual(self.d.import_dialogue(f),1);self.assertEqual(self.d.import_dialogue(f),0)
    def test_changed_catalog_refuses_save(self):
        s=self.d.snapshot('halver');self.d.catalog_stamp-=1
        with self.assertRaisesRegex(ValueError,'catalog changed'):self.d.save('halver',s['version'],s['draft'])
    def test_export_includes_volume(self):
        s=self.d.snapshot('halver');self.d.save('halver',s['version'],dict(s['draft'],volume=.6))
        f=self.root/'profiles.json';self.assertEqual(self.d.export(f),1);self.assertEqual(json.loads(f.read_text())['npcs'][0]['volume'],.6)
    def test_volume_fingerprint_changes_and_default_is_compatible(self):
        s=self.d.snapshot('halver');self.d.registry.encounter('Halver');before=self.d.snapshot('halver')['current']['fingerprint']
        self.d.registry.edit('halver','volume',.6);after=self.d.snapshot('halver')['current']['fingerprint'];self.assertNotEqual(before,after)
        self.d.registry.edit('halver','volume',1);self.assertEqual(before,self.d.snapshot('halver')['current']['fingerprint'])
