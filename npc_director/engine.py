"""NPC casting workspace backed by the companion's existing SQLite registry."""
import copy
import hashlib
import json
from pathlib import Path
import secrets
import sqlite3
import sys
import time
import wave

PROJECT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(PROJECT/'companion'),str(PROJECT/'scripts'),str(PROJECT/'voice_editor')]
from registry import PRESETS,PREFERENCES,name_key,number,validate_voice

DEFAULT_COMPANION=Path('D:/Games/CatsEyeXi/catseyexi-client/Vanacore/addons/ashita/XISpeaks/companion')
FALLBACK="Welcome, adventurer. There is much we have yet to discover beyond these walls."

class Director:
    def __init__(self,companion=DEFAULT_COMPANION):
        self.folder=Path(companion).resolve()
        import pocket_paths
        pocket_paths.ROOT=self.folder;pocket_paths.ASSETS=self.folder
        import registry
        from pocket_catalog import load
        from pocket_service import create_registry
        from service import DEFAULTS
        self.catalog_path=self.folder/'pocket_voices/catalog.json'
        self.catalog=load(self.catalog_path)
        self.catalog_stamp=self.catalog_path.stat().st_mtime_ns
        registry.VOICES[:]=sorted(self.catalog);registry.BLENDING_ENABLED=False
        self.runtime=self.folder/'pocket-runtime';self.runtime.mkdir(exist_ok=True)
        self.backups=self.runtime/'director-backups';self.backups.mkdir(exist_ok=True)
        self.db_path=self.runtime/'npcs.sqlite3'
        if self.db_path.exists():
            with sqlite3.connect(self.db_path) as source,sqlite3.connect(self.backups/f'{time.time_ns()}.sqlite3') as dest:source.backup(dest)
        config=dict(DEFAULTS,random_tuning=False,voice_catalog=self.catalog,voice_pool=list(self.catalog))
        self.registry=registry.Registry(self.db_path,config) if self.db_path.exists() else create_registry(config,self.db_path)
        self.references=json.loads((PROJECT/'data/npc_reference.json').read_text(encoding='utf-8'))['npcs']
        self.associations=json.loads((self.folder/'data/npc_associations.json').read_text(encoding='utf-8'))['associations']
        self.notes_path=self.runtime/'director-notes.json'
        self.notes=json.loads(self.notes_path.read_text(encoding='utf-8')) if self.notes_path.exists() else {}
        self.backend=None

    def names(self):
        result={k:v['name'] for k,v in self.associations.items()}
        result.update({k:v['name'] for k,v in self.references.items()})
        result.update({r['key']:r['name'] for r in self.registry.db.execute('SELECT key,name FROM npcs')})
        return result

    def row(self,key):
        row=self.registry.db.execute('SELECT * FROM npcs WHERE key=?',(key,)).fetchone()
        if row:return dict(row)
        names=self.names()
        if key not in names:raise ValueError('Unknown NPC')
        association=self.associations.get(key,{})
        profile=association.get('profile') if association.get('status')=='confirmed' else None
        preference=(profile or {}).get('preference','unknown')
        row=dict(key=key,name=names[key],auto_voice=self.registry.initial_voice(key,preference),manual_voice=None,preference=preference,muted=0,last_seen=0,encounters=0,auto_speed=1.,auto_pitch=0.,manual_speed=None,manual_pitch=None,approval=None)
        row.update({'preset_'+p:int(p in (profile or {}).get('presets',[])) for p in PRESETS})
        return row

    def version(self,key):
        row=self.row(key)
        for field in ('last_seen','encounters'):row.pop(field,None)
        meta=[self.registry.npc_volume(key),self.registry.npc_effect(key),self.registry.preset_settings()]
        return hashlib.sha256(json.dumps([row,meta],sort_keys=True).encode()).hexdigest()

    def snapshot(self,key):
        row=self.row(key);current=self.registry.public(row)
        auto=copy.deepcopy(row);auto.update(manual_voice=None,manual_speed=None,manual_pitch=None,approval=None)
        automatic=self.registry.public(auto)
        # Pure automatic audition has neutral per-NPC volume/effect.
        automatic.update(volume=1.,effect='inherit')
        draft=dict(voice=current['voice'] or '',speed=current['base_speed'],pitch=current['base_pitch'],volume=current['volume'],effect=current['effect'],preference=current['preference'],presets=current['presets'],muted=current['muted'])
        return dict(key=key,version=self.version(key),current=current,automatic=automatic,draft=draft)

    def profile(self,draft):
        from registry import apply_presets
        from environment_effects import PRESETS as EFFECTS
        validate_voice(draft.get('voice'))
        number(draft.get('speed'),.7,1.3,'NPC base speed');number(draft.get('pitch'),-4,4,'NPC base pitch');number(draft.get('volume'),0,3,'NPC volume')
        if draft.get('preference') not in PREFERENCES:raise ValueError('Invalid gender preference')
        if draft.get('effect') not in ('inherit',*EFFECTS):raise ValueError('Invalid effect')
        if type(draft.get('muted')) is not bool:raise ValueError('Invalid mute state')
        return apply_presets(copy.deepcopy(draft),draft['presets'],self.registry.preset_settings())

    def random_voice(self,draft,eligible=True):
        choices=self.registry.voice_policy.candidates(draft['preference'],draft['presets']) if eligible else sorted(self.catalog)
        choices=[v for v in choices if v!=draft['voice']] or choices
        if not choices:raise ValueError('No eligible voices match these flags')
        return secrets.choice(choices)

    def save(self,key,version,draft,mode='manual'):
        if mode not in ('manual','approve','reset'):raise ValueError('Invalid save mode')
        if mode!='reset':self.profile(draft)
        if self.catalog_path.stat().st_mtime_ns!=self.catalog_stamp:raise ValueError('Voice catalog changed. Restart Director before saving.')
        db=self.registry.db
        with self.registry.lock:
            db.execute('BEGIN IMMEDIATE')
            try:
                if self.version(key)!=version:raise ValueError('NPC settings changed elsewhere. Reload this NPC before saving.')
                row=self.row(key)
                if mode=='approve':
                    automatic=self.snapshot(key)['automatic']
                    if draft['voice']!=automatic['voice'] or draft['presets']!=automatic['presets'] or draft['preference']!=automatic['preference']:
                        raise ValueError('Automatic profile changed. Audition it again before approving.')
                columns=list(row)
                db.execute('INSERT OR IGNORE INTO npcs ('+','.join(columns)+') VALUES ('+','.join('?' for _ in columns)+')',tuple(row.values()))
                if mode=='reset':
                    db.execute('UPDATE npcs SET manual_voice=NULL,manual_speed=NULL,manual_pitch=NULL,approval=NULL WHERE key=?',(key,))
                    db.execute('DELETE FROM metadata WHERE key IN (?,?)',('npc_volume:'+key,'npc_effect:'+key))
                else:
                    db.execute('UPDATE npcs SET manual_voice=?,manual_speed=?,manual_pitch=?,approval=NULL,preference=?,muted=? WHERE key=?',(draft['voice'],draft['speed'],draft['pitch'],draft['preference'],int(draft['muted']),key))
                    for preset in PRESETS:db.execute('UPDATE npcs SET preset_'+preset+'=? WHERE key=?',(int(draft['presets'].get(preset,False)),key))
                    for field in ('volume','effect'):db.execute('INSERT OR REPLACE INTO metadata VALUES (?,?)',('npc_'+field+':'+key,str(draft[field])))
                    if mode=='approve':
                        db.execute('UPDATE npcs SET auto_voice=?,manual_voice=NULL,manual_speed=NULL,manual_pitch=NULL WHERE key=?',(draft['voice'],key))
                        db.execute('DELETE FROM metadata WHERE key IN (?,?)',('npc_volume:'+key,'npc_effect:'+key))
                        npc=self.registry.public(db.execute('SELECT * FROM npcs WHERE key=?',(key,)).fetchone())
                        db.execute('UPDATE npcs SET approval=? WHERE key=?',(npc['fingerprint'],key))
                db.commit()
            except Exception:db.rollback();raise
        return self.snapshot(key)

    def samples(self,key):
        return self.references.get(key,{}).get('samples',[])+self.notes.get(key,{}).get('samples',[])

    def save_notes(self,key,notes,text):
        value=self.notes.setdefault(key,{})
        value['direction']=notes;value['audition']=text
        self.notes_path.write_text(json.dumps(self.notes,indent=2)+'\n',encoding='utf-8')

    def import_dialogue(self,path):
        import re
        known=self.names();count=0
        for line in Path(path).read_text(encoding='utf-8-sig').splitlines():
            line=re.sub(r'^(?:\[[^\]]+\]\s*)+','',line).strip()
            match=re.match(r'^([^:]{1,128})\s*:\s*(.{2,2000})$',line)
            if not match:continue
            key=name_key(match[1])
            if key not in known:continue
            sample={'text':match[2].strip(),'source':'Imported local transcript: '+Path(path).name,'kind':'User transcript — verify speaker'}
            rows=self.notes.setdefault(key,{}).setdefault('samples',[])
            if not any(r['text']==sample['text'] for r in rows):rows.append(sample);count+=1
        self.notes_path.write_text(json.dumps(self.notes,indent=2)+'\n',encoding='utf-8')
        return count

    def export(self,path):
        rows=[]
        for row in self.registry.db.execute('SELECT * FROM npcs ORDER BY key'):
            profile=self.registry.public(row)
            if profile['review_status'] in ('manual','approved'):
                rows.append(dict(name=row['name'],key=row['key'],manual_voice=row['manual_voice'],manual_speed=row['manual_speed'],manual_pitch=row['manual_pitch'],volume=profile['volume'],effect=profile['effect'],approval=row['approval'],auto_voice=row['auto_voice'],preference=row['preference'],presets=profile['presets']))
        Path(path).write_text(json.dumps(dict(format='xispeaks-pocket-director-v1',npcs=rows),indent=2)+'\n',encoding='utf-8')
        return len(rows)

    def render(self,key,profile,text,cancel):
        import torch
        from pocket_backend import PocketBackend
        from preview import measure
        if not text.strip() or len(text)>2000:raise ValueError('Use 1–2000 characters of audition text')
        if not profile['voice']:raise ValueError('No eligible automatic voice')
        if self.backend is None:self.backend=PocketBackend({'voice_catalog':self.catalog},voice_folder=self.catalog_path.parent)
        settings=self.registry.globals()
        self.backend.configure(max(.5,min(2,settings['speed']*profile['speed'])),profile['pitch'],settings['volume']*profile.get('volume',1),settings['pitch_engine'])
        self.backend.configure_environment(**self.registry.effect_profile(key,0,profile.get('effect','inherit')))
        torch.manual_seed(42)
        data=b''.join(self.backend.pcm(text,profile['voice'],cancel))
        if cancel():return None
        output=self.runtime/'director-auditions';output.mkdir(exist_ok=True)
        path=output/f'{time.time_ns()}.wav'
        with wave.open(str(path),'wb') as f:f.setparams((1,2,self.backend.rate,0,'NONE','not compressed'));f.writeframes(data)
        return path,measure(data,self.backend.rate)

    def close(self):
        if self.backend:self.backend.close()
        self.registry.close()
