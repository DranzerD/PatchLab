"""Regenerate the audit statistics. Refuse incomplete or mismatched paired matrices."""
import argparse
from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path
from statistics import mean, median

MODES = ('single', 'feedback', 'full', 'no-adversary')
TASKS = ('quixbugs/gcd', 'quixbugs/bitcount', 'quixbugs/is_valid_parenthesization')
SEEDS = (17, 29)


def ratio(n, d):
    return {'count': n, 'denominator': d, 'rate': n/d if d else None}


def summarize(rows):
    reproduced = [r for r in rows if any(not case['passed'] for case in r.get('baseline', []))]
    complete = [r for r in reproduced if r['verdict'] != 'infrastructure_error']
    accepted = [r for r in complete if 'heldout' in r]
    successes = [r for r in accepted if r['verdict'] == 'verified']
    regressions, counterexamples, unique_catches, probes = [], 0, 0, 0
    for row in complete:
        originally_passing = {tuple(c['args']) for c in row['baseline'] if c['passed']}
        public = {tuple(c['args']) for c in row['baseline']}
        for attempt in row['attempts']:
            cases = attempt.get('development', [])
            if cases and originally_passing:
                regressions.append(all(c['passed'] for c in cases if tuple(c['args']) in originally_passing))
            extra = [c for c in cases if tuple(c['args']) not in public]
            probes += len(attempt.get('generated_cases', []))
            failed = sum(not c['passed'] for c in extra)
            counterexamples += failed
            unique_catches += bool(failed and all(c['passed'] for c in cases if tuple(c['args']) in public))
    roles = defaultdict(lambda: Counter())
    for row in rows:
        for call in row['calls']:
            roles[call['role']].update(calls=1, input=call['input_tokens'], output=call['output_tokens'],
                                       seconds=call['seconds'])
    times = [r['seconds'] for r in complete]
    return dict(trials=len(rows), verdicts=dict(Counter(r['verdict'] for r in rows)),
                verified=ratio(len(successes),len(complete)),
                regression_free=ratio(sum(regressions),len(regressions)),
                false_acceptance=ratio(len(accepted)-len(successes),len(accepted)),
                attempts=mean(len(r['attempts']) for r in complete) if complete else None,
                mean_seconds=mean(times) if times else None, median_seconds=median(times) if times else None,
                mean_success_seconds=mean(r['seconds'] for r in successes) if successes else None,
                roles=roles, generated_inputs=probes, generated_case_failures_including_retests=counterexamples,
                attempts_rejected_only_by_generated_cases=unique_catches)


def analyze(directory):
    rows = [json.loads(p.read_text()) for p in sorted(directory.glob('*.json'))]
    index = {(r['task'], r['seed'], r['mode']):r for r in rows}
    if len(index) != len(rows) or set(index) != set(product(TASKS, SEEDS, MODES)):
        raise ValueError('Incomplete or duplicated task/seed/mode matrix')
    for key in ('model_digest','protocol','code_sha256','output_budget','split_seed','cpu','image'):
        if len({r[key] for r in rows}) != 1:
            raise ValueError(f'Inconsistent {key}')
    for task in TASKS:
        current = [r for r in rows if r['task']==task]
        if len({(r['split_sha256'],r['source_sha256']) for r in current}) != 1:
            raise ValueError('Split or source drift')
    def success(task, seed, mode):
        return index[task,seed,mode]['verdict']=='verified'
    pairs = {}
    for other in ('single','feedback','no-adversary'):
        counts=Counter()
        for task, seed in product(TASKS,SEEDS):
            delta=int(success(task,seed,'full'))-int(success(task,seed,other))
            counts[{1:'full_only',0:'tie',-1:'comparison_only'}[delta]] += 1
        pairs[other]=counts
    return dict(by_mode={m:summarize([r for r in rows if r['mode']==m]) for m in MODES},
                by_task={t:{m:sum(success(t,s,m) for s in SEEDS) for m in MODES} for t in TASKS},
                by_seed={s:{m:sum(success(t,s,m) for t in TASKS) for m in MODES} for s in SEEDS},
                paired_full_vs=pairs)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    data = json.dumps(analyze(args.directory),indent=2)+'\n'
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(data,encoding='utf8')
    else:
        print(data)
