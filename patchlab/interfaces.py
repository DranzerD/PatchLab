"""Paired, single-shot development comparison with the same evidence and budget."""
import argparse
import json
from pathlib import Path
import time

from .__main__ import ROOT, IMAGE
from .edits import render, proposal
from .model import Model, api
from .tasks import TASKS
from .verifier import evaluate

DIGEST='359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7'
DEV=('gcd','bitcount','is_valid_parenthesization')
SEEDS=(17,29)


def check_model():
    if not any(m['name']=='qwen3:4b' and m['digest']==DIGEST for m in api('tags')['models']):
        raise RuntimeError('Pinned qwen3:4b digest unavailable')


def compare(output, statement_only=False):
    check_model()
    output.mkdir(parents=True,exist_ok=True)
    for i,name in enumerate(DEV):
        task=TASKS[name]
        source=(ROOT/'fixtures'/(name+'.py')).read_text()
        evidence=evaluate(source,task.public,IMAGE,task)
        for j,seed in enumerate(SEEDS):
            interfaces=['statement'] if statement_only else ['legacy','indexed','function']
            shift=(i+j)%len(interfaces)
            for interface in interfaces[shift:]+interfaces[:shift]:
                path=output/f'{name}-{seed}-{interface}.json'
                if path.exists():
                    raise FileExistsError(path)
                start=time.monotonic()
                calls=[]
                model=Model('qwen3:4b',seed,512,calls,False,task)
                view,fields,instruction=proposal(source,name,interface)
                reply=model.ask('repair',instruction,dict(contract=task.contract,source=view,evidence=evidence),512,fields=fields)
                record=dict(task=name,seed=seed,interface=interface,model_digest=DIGEST,budget=512,calls=calls,valid=False,verified=False)
                try:
                    candidate,record['diff']=render(source,name,reply,interface)
                except ValueError as exc:
                    record['error']=str(exc)
                else:
                    record['valid']=True
                    rows=evaluate(candidate,task.public,IMAGE,task)
                    record['development']=rows
                    if all(r['passed'] for r in rows):
                        record['grade']=evaluate(candidate,task.heldout(20261123),IMAGE,task)
                        record['verified']=all(r['passed'] for r in record['grade'])
                record['seconds']=time.monotonic()-start
                path.write_text(json.dumps(record,indent=2))
                print(path.name,record['valid'],record['verified'],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('output',type=Path)
    parser.add_argument('--statement-only',action='store_true')
    args=parser.parse_args()
    compare(args.output,args.statement_only)
