"""Blind test-generation replay of distinct, publicly passing model patches."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from patchlab.algorithms import ALGORITHMS,key
from patchlab.interfaces import check_model
from patchlab.model import Model
from patchlab.probes import typed_probes
from patchlab.sprint import IMAGE,SPLIT
from patchlab.verifier import evaluate


def collect():
    pool={}
    for phase in ('trials','typed-tests','interface-controls'):
        for p in sorted((ROOT/'experiments/sprint'/phase).glob('*.json')):
            r=json.loads(p.read_text())
            name=r['task'].split('/')[-1]
            for a in r.get('attempts',[r]):
                public=a.get('development',[])
                if public and all(x['passed'] for x in public) and 'diff' in a:
                    pool.setdefault((name,a['diff']),[]).append(p)
    return pool


def study(output):
    check_model()
    records=[]
    for (name,diff),locations in collect().items():
        task=ALGORITHMS[name]
        source=(ROOT/'fixtures'/(name+'.py')).read_text()
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/(name+'.py')
            shutil.copyfile(ROOT/'fixtures'/dest.name,dest)
            patch=Path(d)/'edit.patch'
            patch.write_bytes(diff.encode())
            subprocess.run(['git','apply',str(patch)],cwd=d,check=True)
            candidate=dest.read_text()
        hidden=task.heldout(SPLIT)
        exclude={key(a) for a in task.public+hidden}
        calls=[]
        model=Model('qwen3:4b',13,128,calls,False)
        proposed=typed_probes(model,source,task,dict(contract=task.contract,patch=diff,already_tested=task.public))
        probes={}
        for args in proposed:
            if task.valid(args) and key(args) not in exclude:
                probes[key(args)]=args
        generated=[a for a in task.heldout(96521) if key(a) not in exclude][:4]
        record=dict(task=name,diff=diff,origins=[str(p.relative_to(ROOT)) for p in locations],calls=calls)
        for label,inputs in [('model',list(probes.values())),('deterministic',generated)]:
            record[label]=evaluate(candidate,inputs,IMAGE,task) if inputs else []
        record['public']=evaluate(candidate,task.public,IMAGE,task)
        record['grade']=evaluate(candidate,hidden,IMAGE,task)
        records.append(record)
    output.write_text(json.dumps(records,indent=2))
    print('Unique candidates:',len(records))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('output',type=Path)
    study(parser.parse_args().output)
