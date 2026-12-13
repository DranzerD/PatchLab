"""Validate and summarize semantic trial evidence, retaining separate task families."""
from collections import Counter,defaultdict
from itertools import product
from pathlib import Path
import argparse
import json
from statistics import mean,median
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from patchlab.semantic.cases import FRESH
from patchlab.semantic.run import DEV,SEEDS,selected
from patchlab.interfaces import DIGEST


def metrics(rows):
    attempts=[a for r in rows for a in r['attempts']]
    calls=[c for r in rows for c in r['calls']]
    times=[r['seconds'] for r in rows]
    graded=[r for r in rows if 'heldout' in r]
    return dict(trials=len(rows),verified=sum(r['verdict']=='verified' for r in rows),
                graded=len(graded),false_acceptance=sum(r['verdict']=='false_acceptance' for r in graded),
                attempts=len(attempts),valid=sum(a['valid'] for a in attempts),
                duplicates=sum('duplicate_of' in a for a in attempts),
                mean_seconds=mean(times),median_seconds=median(times),
                input_tokens=sum(c['input_tokens'] for c in calls),output_tokens=sum(c['output_tokens'] for c in calls),
                roles=Counter(c['role'] for c in calls),
                generated_tests=sum(len(a.get('generated_results',[])) for a in attempts),
                probe_rejections=sum(any(not x['passed'] for x in a.get('generated_results',[])) for a in attempts),
                successes=[f"{r['task']}/{r['seed']}" for r in rows if r['verdict']=='verified'])


def load(folder):
    return [json.loads(p.read_text()) for p in sorted(folder.glob('*.json'))]


def summarize(folder):
    dev=load(folder/'development')
    final=load(folder/'final')
    choice=selected(folder/'development')
    arms=[('single','previous'),('single',choice),('feedback',choice),('full',choice)]
    expected={(name,seed,m,i) for name,seed,(m,i) in product(FRESH,SEEDS,arms)}
    expected.update((name,0,'mutation','line') for name in FRESH)
    if len(final)!=len(expected) or {(r['task'],r['seed'],r['mode'],r['interface']) for r in final}!=expected:
        raise ValueError('Incomplete or duplicated final design')
    if len(dev)!=36:
        raise ValueError('Incomplete development design')
    for name in FRESH:
        fingerprints={(r['source_hash'],r['split_hash']) for r in final if r['task']==name}
        if len(fingerprints)!=1:
            raise ValueError('Source or grading split changed')
    for r in dev+final:
        if r['model_digest']!=DIGEST or sum(c['output_tokens'] for c in r['calls'])>512:
            raise ValueError('Model or inference-budget mismatch')
        if 'heldout' in r:
            if all(x['passed'] for x in r['heldout'])!=(r['verdict']=='verified'):
                raise ValueError('Inconsistent grade')
        if not any(not x['passed'] for x in r['baseline']):
            raise ValueError(f"Failure not reproduced: {r['task']}")
    result=dict(development={i:metrics([r for r in dev if r['interface']==i]) for i in ('statement','line','block')},
                selected=choice)
    for split in ('all','QuixBugs','Humanize'):
        group=[r for r in final if split=='all' or (r['task'] in ('natural_list','fractional'))==(split=='Humanize')]
        result[split]={f'{m}/{i}':metrics([r for r in group if (r['mode'],r['interface'])==(m,i)])
                       for m,i in arms+[('mutation','line')]}
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    args.output.write_text(json.dumps(summarize(args.folder),indent=2))
