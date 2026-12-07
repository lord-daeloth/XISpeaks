import json,unittest
from pathlib import Path
class ReleaseSeedTests(unittest.TestCase):
    def test_profiles_reference_current_catalog_without_history(self):
        root=Path(__file__).resolve().parents[1]
        data=json.loads((root/'data/release_npc_overrides.json').read_text())
        catalog=json.loads((root/'data/pocket-catalog.json').read_text())
        self.assertEqual(data['schema'],2)
        self.assertTrue(any(n['manual_voice'] for n in data['npcs']))
        self.assertTrue(any(n['approval'] for n in data['npcs']))
        for npc in data['npcs']:
            self.assertNotIn('last_seen',npc);self.assertNotIn('encounters',npc)
            for field in ('manual_voice','auto_voice'):
                if npc[field]:self.assertIn(npc[field],catalog)
