"""Historical NPC metadata migration shared by Pocket installations."""
from contextlib import closing
import sqlite3,json
from pathlib import Path
from pocket_paths import ROOT
import registry

def migrate_pacing_and_moogles(db,path):
    marker='piper_pacing_moogles_v1'
    if db.db.execute('SELECT 1 FROM metadata WHERE key=?',(marker,)).fetchone():return
    if str(path)!=':memory:':
        backup=Path(str(path)+'.before-moogles.bak')
        if not backup.exists():
            with closing(sqlite3.connect(str(backup))) as target:db.db.backup(target)
    catalog=json.loads((ROOT/'data/moogle_associations.json').read_text(encoding='utf-8'))
    with db.lock,db.db:
        for item in catalog['npcs']:
            key=registry.name_key(item['name']);speed,pitch=registry.choose_tuning(key)
            voice=db.initial_voice(key,'unknown')
            db.db.execute('INSERT OR IGNORE INTO npcs (key,name,auto_voice,auto_speed,auto_pitch) VALUES (?,?,?,?,?)',
                (key,item['name'],voice,speed,pitch))
            db.db.execute('UPDATE npcs SET preset_moogle=1,approval=NULL WHERE key=?',(key,))
        db.db.execute('INSERT INTO metadata VALUES (?,?)',(marker,'1'))
