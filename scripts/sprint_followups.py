"""Summarize the separate interface and tester follow-ups without pooling their trials."""
import argparse
from collections import Counter
import json
from pathlib import Path

from sprint_metrics import ALGORITHMS, metrics


def read(directory):
    return [json.loads(p.read_text()) for p in sorted(directory.glob('*.json'))]


def counts(rows):
    return dict(observations=len(rows),infrastructure_errors=sum(bool(r.get('infrastructure_error')) for r in rows),
                valid=sum(r['valid'] for r in rows),verified=sum(r['verified'] for r in rows),
                input_tokens=sum(c['input_tokens'] for r in rows for c in r['calls']),
                output_tokens=sum(c['output_tokens'] for r in rows for c in r['calls']))


def summarize(directory):
    dev=read(directory/'interfaces')
    controls=read(directory/'interface-controls')
    trials=read(directory/'trials')
    typed=read(directory/'typed-tests')
    if len({(r['task'],r['seed'],r['interface']) for r in dev})!=24:
        raise ValueError('Incomplete development experiment')
    if {(name,i) for name in ALGORITHMS for i in ('legacy','function')}!={(r['task'],r['interface']) for r in controls}:
        raise ValueError('Incomplete interface controls')
    if {r['task'].split('/')[-1] for r in typed}!=set(ALGORITHMS) or len(typed)!=17:
        raise ValueError('Incomplete native tester follow-up')
    singles=[r for r in trials if r['seed']==17 and r['mode']=='single']
    full={r['task']:r for r in trials if r['seed']==17 and r['mode']=='full'}
    for r in typed:
        for field in ('split_sha256','model_digest','source_sha256','output_budget','image','seed'):
            assert r[field]==full[r['task']][field],field
    for r in controls:
        match=full['quixbugs/'+r['task']]
        assert r['split_sha256']==match['split_sha256'] and r['model_digest']==match['model_digest']
    compared={i:counts([r for r in controls if r['interface']==i]) for i in ('legacy','function')}
    compared['statement']=counts([dict(**r,valid=r['attempts'][0]['valid'],verified=r['verdict']=='verified') for r in singles])
    return dict(development={i:counts([r for r in dev if r['interface']==i]) for i in ('legacy','indexed','function','statement')},
                heldout_single_shot=compared,typed_followup=metrics(typed),
                changed_verdicts={r['task']:[full[r['task']]['verdict'],r['verdict']]
                                  for r in typed if r['verdict']!=full[r['task']]['verdict']})


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    args.output.write_text(json.dumps(summarize(args.directory),indent=2)+'\n')
