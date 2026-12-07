"""Build one self-contained Pocket beta ZIP without personal runtime data."""
import argparse,hashlib,json,shutil,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'companion'))
from pocket_paths import ASSETS,MODEL
from pocket_catalog import validate
VERSION='v1.0.0-beta.5'
STAGE=ROOT/'build/beta5-release/XISpeaks'
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def distributable(relative):
    parts=relative.parts
    if any(p in ('pocket-runtime','__pycache__','.git') for p in parts):return False
    if relative.suffix in ('.sqlite3','.wav','.pyc') or '.sqlite3.' in relative.name:return False
    if parts[:2]==('companion','cache'):return False
    if relative.as_posix()=='companion/config.json':return False
    return True

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--voices',type=Path);parser.add_argument('--zip',action='store_true');args=parser.parse_args()
    if not args.zip:
        if STAGE.exists():raise RuntimeError('Stage already exists; use a fresh staging folder')
        if args.voices is None:parser.error('--voices is required for staging')
        catalog=json.loads((ROOT/'data/pocket-catalog.json').read_text(encoding='utf-8'))
        validate(catalog,args.voices)
        corrections=json.loads((ROOT/'data/release_npc_overrides.json').read_text())
        assert corrections.get('schema') == 2
        shutil.copytree(ROOT/'addon/XISpeaks',STAGE)
        companion=STAGE/'companion';shutil.copytree(ROOT/'build/beta5-frozen/XISpeaks-Companion',companion)
        voices=companion/'pocket_voices';voices.mkdir()
        shutil.copyfile(ROOT/'data/pocket-catalog.json',voices/'catalog.json')
        for name in sorted({v['model'] for v in catalog.values()}):shutil.copyfile(args.voices/name,voices/name)
        old=ROOT/'build/release-assets'
        shutil.copytree(old/'licenses',STAGE/'licenses')
        shutil.copytree(old/'companion/models',companion/'models')
        shutil.copytree(old/'companion/tools',companion/'tools')
        data=companion/'data';data.mkdir()
        for name in ('npc_associations.json','release_npc_overrides.json','moogle_associations.json'):shutil.copyfile(ROOT/'data'/name,data/name)
        for src,dst in [('README.md','README.txt'),('LICENSE','LICENSE'),('packaging/THIRD-PARTY.md','THIRD-PARTY.md'),('packaging/START-XISpeaks.cmd','START-XISpeaks.cmd'),('packaging/START-Voice-Catalog.cmd','START-Voice-Catalog.cmd')]:shutil.copyfile(ROOT/src,STAGE/dst)
        lines=['# Voice attribution and recorded terms','','Custom profiles preserve their supplied permission notes; these notes are not a new license grant.','','| Profile | Credit / source | License or supplied permission notes |','|---|---|---|']
        for key,v in catalog.items():
            clean=lambda x:str(x).replace('|','/').replace('\n',' ')
            lines.append('| '+key+' | '+clean(v.get('source') or v.get('credit','Unspecified'))+' | '+clean(v.get('license') or v.get('permission_notes','Unspecified'))+' |')
        (STAGE/'VOICE-LICENSES.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
        source=STAGE/'source';source.mkdir()
        for folder in ('addon/XISpeaks','companion','scripts','packaging','voice_editor','docs'):
            shutil.copytree(ROOT/folder,source/folder,ignore=shutil.ignore_patterns('__pycache__','output','*.pyc'))
        shutil.copyfile(ROOT/'LICENSE',source/'LICENSE')
        for name in ('rubberband-4.0.0.tar.bz2','libsndfile-1.2.2.zip'):shutil.copyfile(old/'source'/name,source/name)
        print('STAGED',len(catalog),'voices',flush=True);return
    # Runtime self-tests may exist under staging; never ship them.
    files=sorted(p for p in STAGE.rglob('*') if p.is_file() and distributable(p.relative_to(STAGE)) and p.name!='SHA256SUMS.json')
    assert not any(p.name in ('token','pocket-development.json') or p.suffix in ('.sqlite3','.wav') for p in files)
    catalog=json.loads((STAGE/'companion/pocket_voices/catalog.json').read_text())
    states=[p for p in files if p.parent==STAGE/'companion/pocket_voices' and p.suffix=='.safetensors']
    assert {p.name for p in states}=={v['model'] for v in catalog.values()}
    manifest={p.relative_to(STAGE).as_posix():digest(p) for p in files}
    (STAGE/'SHA256SUMS.json').write_text(json.dumps(manifest,indent=2))
    out=ROOT/'dist/beta5';out.mkdir(parents=True,exist_ok=True)
    archive=out/f'XISpeaks-{VERSION}-windows-x64.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in files+[STAGE/'SHA256SUMS.json']:
            z.write(p,'XISpeaks/'+p.relative_to(STAGE).as_posix())
    (out/'SHA256SUMS.txt').write_text(digest(archive)+'  '+archive.name+'\n')
    size=archive.stat().st_size
    print(archive.name,size,'bytes;',round(size/1024**3,3),'GiB; fits GitHub:',size<2*1024**3,flush=True)
    if size>=2*1024**3:raise SystemExit('ZIP exceeds GitHub single-asset limit; do not upload')
if __name__=='__main__':main()
