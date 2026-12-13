"""Analyze the registered sprint matrix and check the completeness of each paired run."""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import random
from statistics import mean, median
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from patchlab.algorithms import ALGORITHMS, key
from patchlab.sprint import BUDGET, MODES, SPLIT


def metrics(rows):
    attempts=[a for r in rows for a in r['attempts']]
    calls=[c for r in rows for c in r['calls']]
    graded=[r for r in rows if 'heldout' in r]
    generation=[a for a in attempts if 'generated_results' in a]
    original_passes=[]
    for r in rows:
        passed_keys={key(x['args']) for x in r['baseline'] if x['passed']}
        for a in r['attempts']:
            if passed_keys and 'development' in a:
                original_passes.append(all(x['passed'] for x in a['development'] if key(x['args']) in passed_keys))
    return dict(trials=len(rows),verified=sum(r['verdict']=='verified' for r in rows),
                graded=len(graded),false_acceptances=sum(r['verdict']=='false_acceptance' for r in rows),
                attempts=len(attempts),valid=sum(a['valid'] for a in attempts),
                duplicates=sum('duplicate_of' in a for a in attempts),
                executed=sum('development' in a for a in attempts),
                regression_free=sum(original_passes),regression_eligible=len(original_passes),
                attempts_per_trial=len(attempts)/len(rows),mean_seconds=mean(r['seconds'] for r in rows),
                median_seconds=median(r['seconds'] for r in rows),
                input_tokens=sum(c['input_tokens'] for c in calls),output_tokens=sum(c['output_tokens'] for c in calls),
                role_calls=Counter(c['role'] for c in calls),generated_inputs=sum(len(a['generated_cases']) for a in generation),
                unique_catches=sum(any(not x['passed'] for x in a['generated_results']) for a in generation),
                verdicts=Counter(r['verdict'] for r in rows))


def pairs(rows):
    lookup={(r['task'],r['mode']):int(r['verdict']=='verified') for r in rows}
    tasks=sorted({task for task,_ in lookup})
    out={}
    for other in ('single','feedback','no-adversary'):
        diff=[lookup[t,'full']-lookup[t,other] for t in tasks]
        rng=random.Random(803)
        bootstrap=sorted(mean(rng.choices(diff,k=len(diff))) for _ in range(10000))
        out[other]=dict(wins=diff.count(1),ties=diff.count(0),losses=diff.count(-1),
                        delta=mean(diff),paired_bootstrap_95=[bootstrap[249],bootstrap[9749]])
    return out


def analyze(directory):
    rows=[json.loads(p.read_text()) for p in sorted(directory.glob('*.json'))]
    names=sorted(ALGORITHMS)
    ids={(r['task'].split('/')[-1],r['seed'],r['mode']) for r in rows}
    required=set(product(names,[17],MODES))|set(product(names[:4],[29],MODES))
    if len(rows)!=len(ids) or ids!=required:
        raise ValueError('Incomplete or duplicated planned matrix')
    for field in ('protocol','model_digest','image','code_sha256','split_seed','output_budget'):
        if len({r[field] for r in rows})!=1:
            raise ValueError('Inconsistent '+field)
    for name in names:
        fingerprints={(r['source_sha256'],r['split_sha256']) for r in rows if r['task']=='quixbugs/'+name}
        if len(fingerprints)!=1:
            raise ValueError('Task or split drift')
    for r in rows:
        if sum(c['output_tokens'] for c in r['calls'])>BUDGET or r['split_seed']!=SPLIT:
            raise ValueError('Budget or split violation')
        if r['verdict']=='infrastructure_error':
            raise ValueError('Infrastructure failure: '+r['task'])
        hidden=ALGORITHMS[r['task'].split('/')[-1]].heldout(SPLIT)
        if 'heldout' in r and [x['args'] for x in r['heldout']]!=hidden:
            raise ValueError('Wrong final cases')
        if 'heldout' in r and all(x['passed'] for x in r['heldout'])!=(r['verdict']=='verified'):
            raise ValueError('Verdict inconsistent with final grade')
    out={}
    for seed in (17,29):
        selected=[r for r in rows if r['seed']==seed]
        out[str(seed)]=dict(modes={m:metrics([r for r in selected if r['mode']==m]) for m in MODES},paired=pairs(selected),
                            categories={c:{m:metrics([r for r in selected if r['mode']==m and r['category']==c])['verified']
                                           for m in MODES} for c in sorted({r['category'] for r in selected})},
                            tasks={t:{r['mode']:r['verdict'] for r in selected if r['task']==t} for t in sorted({r['task'] for r in selected})})
    return out


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    report=json.dumps(analyze(args.directory),indent=2)
    if args.output:
        args.output.write_text(report+'\n')
    else:
        print(report)
