import json,sys
from common import RUNS
for run in sys.argv[1:]:
    for p in sorted((RUNS/run).glob('*/*.score.json')):
        r=json.loads(p.read_text())
        if r['faults']:
            print(run,p.parent.name,p.stem.split('.')[0],r['faults'],'|',r['whisper'][:110],'| sim',r['similarity'],'clear',r['clear_share'],'br',r['bright'],'sps',r['sec_per_syllable'],'pause',r['longest_pause'])
