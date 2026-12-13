"""Development and locked semantic-repair campaigns."""
import argparse
import hashlib
import json
import time
from pathlib import Path

from ..algorithms import ALGORITHMS
from ..interfaces import DIGEST, check_model
from ..model import Model
from ..sprint import BUDGET, IMAGE, ROOT, graph_run
from ..verifier import evaluate
from .editor import Editor

DEV=('get_factors','lcs_length','mergesort','possible_change','powerset','kth')
SEEDS=(13,31)


def trial(output,task,source,seed,mode,interface,split):
    path=output/f'{task.name}-{seed}-{mode}-{interface}.json'
    hidden=task.heldout(split)
    record=dict(task=task.name,seed=seed,mode=mode,interface=interface,model_digest=DIGEST,image=IMAGE,
                budget=BUDGET,attempts=[],calls=[],split_seed=split,
                source_hash=hashlib.sha256(source.encode()).hexdigest(),
                split_hash=hashlib.sha256(json.dumps(hidden).encode()).hexdigest())
    started=time.monotonic()
    model=Model('qwen3:4b',seed,BUDGET,record['calls'],False)
    editor=Editor(source,task.name,interface)
    if mode=='mutation':
        from .mutate import search
        search(task,source,hidden,record)
    else:
        graph_run(task,source,hidden,model,mode,record,native_tests=True,
                  editor=None if interface=='previous' else editor)
    record['seconds']=round(time.monotonic()-started,3)
    path.write_text(json.dumps(record,indent=2))
    if record['verdict']=='verified':
        path.with_suffix('.patch').write_bytes(record['attempts'][-1]['diff'].encode())
    print(path.stem,record['verdict'],flush=True)


def selected(dev):
    scores={}
    for label in ('statement','line','block'):
        rows=[json.loads(p.read_text()) for p in dev.glob(f'*-{label}.json')]
        if {(r['task'],r['seed']) for r in rows}!={(n,s) for n in DEV for s in SEEDS} or len(rows)!=12:
            raise ValueError('Incomplete development comparison')
        scores[label]=(sum(r['verdict']=='verified' for r in rows),
                       sum(a['valid'] for r in rows for a in r['attempts']),-('line','statement','block').index(label))
    return max(scores,key=scores.get)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('stage',choices=['development','final'])
    parser.add_argument('output',type=Path)
    parser.add_argument('--development',type=Path,default=ROOT/'experiments/semantic/development')
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    if any(args.output.glob('*.json')):
        parser.error('Use an empty trial directory')
    check_model()
    if args.stage=='development':
        for i,name in enumerate(DEV):
            source=(ROOT/'fixtures'/(name+'.py')).read_text()
            for j,seed in enumerate(SEEDS):
                labels=['statement','line','block']
                shift=(i+j)%3
                for label in labels[shift:]+labels[:shift]:
                    trial(args.output,ALGORITHMS[name],source,seed,'single',label,39271)
    else:
        from .cases import FRESH
        interface=selected(args.development)
        for i,task in enumerate(FRESH.values()):
            source=(ROOT/'fixtures/semantic'/(task.name+'.py')).read_text(encoding='utf8')
            for j,seed in enumerate(SEEDS):
                arms=[('single','previous'),('single',interface),('feedback',interface),('full',interface)]
                start=(i+j)%4
                for mode,label in arms[start:]+arms[:start]:
                    trial(args.output,task,source,seed,mode,label,81263)
            trial(args.output,task,source,0,'mutation','line',81263)


if __name__=='__main__':
    main()
