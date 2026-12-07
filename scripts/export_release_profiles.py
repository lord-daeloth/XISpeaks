"""Snapshot a live Pocket database and export portable, history-free release profiles."""
import argparse,json,sqlite3,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'companion'),str(ROOT/'scripts')]
import registry,pocket_catalog
from service import DEFAULTS
from release_overrides import profile,empty_profile
from import_npc_catalog import import_catalog
from npc_migrations import migrate_pacing_and_moogles

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database',type=Path,required=True)
    parser.add_argument('--catalog',type=Path,default=ROOT/'pocket_voices/catalog.json')
    args=parser.parse_args()
    runtime=ROOT/'pocket-runtime';runtime.mkdir(exist_ok=True)
    snapshot=runtime/('profile-snapshot-'+str(time.time_ns())+'.sqlite3')
    with sqlite3.connect(args.database.resolve().as_uri()+'?mode=ro',uri=True) as src,sqlite3.connect(snapshot) as dst:src.backup(dst)
    catalog=pocket_catalog.load(args.catalog);registry.VOICES[:]=sorted(catalog);registry.BLENDING_ENABLED=False
    config=dict(DEFAULTS,random_tuning=False,voice_pool=list(catalog),voice_catalog=catalog)
    db=registry.Registry(snapshot,config);base=registry.Registry(':memory:',config)
    try:
        import_catalog(base,json.loads((ROOT/'data/npc_associations.json').read_text()))
        migrate_pacing_and_moogles(base,':memory:')
        records=[];missing=[];stale=[]
        for row in db.db.execute('SELECT * FROM npcs ORDER BY key'):
            old=base.db.execute('SELECT * FROM npcs WHERE key=?',(row['key'],)).fetchone()
            current=profile(row);volume=db.npc_volume(row['key']);effect=db.npc_effect(row['key'])
            if current==(profile(old) if old else empty_profile()) and volume==1 and effect=='inherit':continue
            if row['manual_voice'] and row['manual_voice'] not in catalog:
                missing.append(dict(name=row['name'],voice=row['manual_voice']))
                current.update(manual_voice=None,approval=None)
            if row['approval'] and db.public(row)['review_status']!='approved':
                stale.append(row['name']);current['approval']=None
            records.append(dict(name=row['name'],**current,auto_voice=row['auto_voice'] if row['auto_voice'] in catalog else None,volume=volume,effect=effect))
        (ROOT/'data/release_npc_overrides.json').write_text(json.dumps(dict(schema=2,npcs=records,type_tuning=db.preset_settings()),indent=2)+'\n',encoding='utf-8')
        report=dict(snapshot=str(snapshot),profiles=len(records),missing_voices=missing,stale_approvals=stale)
        (runtime/'profile-export-report.json').write_text(json.dumps(report,indent=2)+'\n')
        print('Exported',len(records),'profiles; missing voices:',len(missing),'stale approvals:',len(stale))
    finally:db.close();base.close()
if __name__=='__main__':main()
