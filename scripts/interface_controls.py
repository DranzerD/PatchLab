"""Post-selection interface controls on frozen held-out tasks, with single-shot settings."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
from urllib.error import HTTPError

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from patchlab.algorithms import ALGORITHMS
from patchlab.edits import proposal, render
from patchlab.interfaces import check_model, DIGEST
from patchlab.model import Model
from patchlab.sprint import BUDGET, IMAGE, SPLIT
from patchlab.verifier import evaluate


def compare(output, resume=False):
    check_model()
    output.mkdir(parents=True,exist_ok=True)
    if not resume and any(output.glob('*.json')):
        raise FileExistsError('Select a fresh output directory')
    for i,(name,task) in enumerate(sorted(ALGORITHMS.items())):
        source=(ROOT/'fixtures'/(name+'.py')).read_text()
        hidden=task.heldout(SPLIT)
        for interface in (('legacy','function') if i%2==0 else ('function','legacy')):
            path=output/f'{name}-{interface}.json'
            if resume and path.exists():
                prior=json.loads(path.read_text())
                if (prior['seed'],prior['model_digest'],prior['budget'],prior['task'],prior['interface'])!=(17,DIGEST,BUDGET,name,interface):
                    raise ValueError('Resume configuration mismatch')
                continue
            start=time.monotonic()
            baseline=evaluate(source,task.public,IMAGE,task)
            calls=[]
            client=Model('qwen3:4b',17,BUDGET,calls,False)
            view,fields,instruction=proposal(source,name,interface)
            errors=[]
            edit=None
            for _ in range(2):
                try:
                    edit=client.ask('repair',instruction,dict(contract=task.contract,function=view,observations=baseline),
                                    BUDGET,fields=fields)
                    break
                except HTTPError as exc:
                    errors.append(dict(status=exc.code,detail=exc.read(1024).decode(errors='replace')))
                    if exc.code<500:
                        raise
            record=dict(task=name,interface=interface,seed=17,model_digest=DIGEST,budget=BUDGET,image=IMAGE,
                        split_sha256=hashlib.sha256(json.dumps(hidden).encode()).hexdigest(),
                        baseline=baseline,calls=calls,valid=False,verified=False,proposal=edit,transport_errors=errors)
            if edit is None:
                record['infrastructure_error']=True
                record['seconds']=time.monotonic()-start
                path.write_text(json.dumps(record,indent=2))
                continue
            try:
                candidate,record['diff']=render(source,name,edit,interface)
            except ValueError as exc:
                record['error']=str(exc)
            else:
                record['valid']=True
                rows=evaluate(candidate,task.public,IMAGE,task)
                record['development']=rows
                if all(r['passed'] for r in rows):
                    record['heldout']=evaluate(candidate,hidden,IMAGE,task)
                    record['verified']=all(r['passed'] for r in record['heldout'])
            record['seconds']=time.monotonic()-start
            (output/f'{name}-{interface}.json').write_text(json.dumps(record,indent=2))
            print(name,interface,record['valid'],record['verified'],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--resume',action='store_true')
    args=parser.parse_args()
    compare(args.output,args.resume)
