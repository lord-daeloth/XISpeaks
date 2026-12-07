"""Batch Pocket catalog RMS calibration using the editor's preview signal path."""
import argparse
import json
from pathlib import Path
import sys
import time
import wave

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'companion'),str(ROOT/'voice_editor')]
from audio_effects import process_pcm
from preview import measure

TEXT='Welcome, adventurer. There is much we have yet to discover beyond these walls.'
DEFAULT=Path('D:/Games/CatsEyeXi/catseyexi-client/Vanacore/addons/ashita/XISpeaks/companion')

def adjust(pcm,old):
    def metrics(gain):return measure(process_pcm(pcm,volume=gain))
    before=metrics(old)
    if before['rms_dbfs'] is not None and -21<=before['rms_dbfs']<=-18:
        return old,before,before,'unchanged'
    if measure(pcm)['rms_dbfs'] is None:raise ValueError('Silent sample; unchanged')
    # Solve with the actual playback gain/soft-limiter, not a linear approximation.
    low,high=0.0,3.0
    for _ in range(30):
        mid=(low+high)/2
        level=metrics(mid)['rms_dbfs']
        if level is None or level < -19.5:low=mid
        else:high=mid
    gain=round((low+high)/2,6);after=metrics(gain)
    status='adjusted' if after['rms_dbfs'] is not None and -21<=after['rms_dbfs']<=-18 else 'gain-limit'
    return gain,before,after,status

def save_json(path,data):
    temp=path.with_suffix(path.suffix+'.tmp')
    temp.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    temp.replace(path)

def apply_catalog(path,original,document,backup):
    if path.read_bytes()!=original:raise RuntimeError('Catalog changed during calibration. No changes applied; close the editor and rerun.')
    backup.write_bytes(original)
    save_json(path,document)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--companion',type=Path,default=DEFAULT)
    parser.add_argument('--catalog',type=Path)
    parser.add_argument('--apply',action='store_true',help='Save volume changes after completing the pass (default: report only)')
    parser.add_argument('--limit',type=int,help='Only test the first N voices')
    args=parser.parse_args()
    if args.limit is not None and args.limit<1:parser.error('--limit must be positive')
    folder=args.companion.resolve();path=(args.catalog or folder/'pocket_voices/catalog.json').resolve()
    import pocket_paths
    pocket_paths.ROOT=folder;pocket_paths.ASSETS=folder
    from pocket_catalog import validate
    from preview import Renderer
    original=path.read_bytes();document=json.loads(original.decode('utf-8-sig'))
    catalog=validate(document,path.parent)
    output=folder/'pocket-runtime/volume-calibration'/str(time.time_ns());output.mkdir(parents=True)
    renderer=Renderer();results=[]
    report={'sentence':TEXT,'seed':42,'mode':'fixed','range_dbfs':[-21,-18],'target_dbfs':-19.5,'catalog':str(path),'applied':False,'voices':results}
    save_json(output/'catalog-before.json',document)
    print(f'{len(catalog)} voices. Seed 42; RMS target -21 to -18 dBFS.\nClose the catalog editor while this runs.\nReport: {output}',flush=True)
    keys=sorted(catalog)[:args.limit]
    try:
        for i,key in enumerate(keys,1):
            row={'voice':key,'old_volume':catalog[key]['volume']};results.append(row)
            print(f'[{i}/{len(keys)}] {key}: rendering...',flush=True)
            try:
                wav=output/'sample.wav'
                renderer.render(key,dict(catalog[key],volume=1.0),path.parent,TEXT,wav,lambda:False,mode='fixed',seed=42)
                with wave.open(str(wav),'rb') as f:pcm=f.readframes(f.getnframes())
                gain,before,after,status=adjust(pcm,catalog[key]['volume'])
                row.update(new_volume=gain,before=before,after=after,status=status)
                document[key]['volume']=gain
                print(f"  {before['rms_dbfs']} -> {after['rms_dbfs']:.2f} dBFS; volume {gain*100:.1f}% ({status})",flush=True)
            except Exception as error:
                row.update(status='error',error=str(error));print(f'  ERROR: {error}',flush=True)
            save_json(output/'report.json',report)
            save_json(output/'catalog-proposed.json',document)
        if args.apply:
            backup=path.parent/'catalog-backups'/f'{time.time_ns()}-volume-calibration.json';backup.parent.mkdir(exist_ok=True)
            apply_catalog(path,original,document,backup)
            report.update(applied=True,backup=str(backup));save_json(output/'report.json',report)
        counts={status:sum(r['status']==status for r in results) for status in ('adjusted','unchanged','gain-limit','error')}
        print(('SAVED' if args.apply else 'DRY RUN (catalog unchanged)'),counts,flush=True)
        print('Reopen the catalog editor to see changes. Report: '+str(output/'report.json'),flush=True)
    finally:
        if renderer.backend:renderer.backend.close()

if __name__=='__main__':
    try:main()
    except KeyboardInterrupt:print('\nCancelled; catalog not applied. Partial report retained.');sys.exit(130)
