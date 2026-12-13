"""Summarize a directory of paired trial JSON records."""
from collections import defaultdict
import json
from pathlib import Path
from statistics import mean
import sys


def summarize(records):
    groups = defaultdict(list)
    for r in records:
        groups[(r.get('protocol', 'initial'), r['task'], r.get('model_digest', 'unavailable'), r['mode'])].append(r)
    result = []
    for (protocol, task, digest, mode), runs in sorted(groups.items()):
        reproduced = [r for r in runs if r['verdict'] not in ('unreproduced', 'infrastructure_error')]
        accepted = [r for r in reproduced if 'heldout' in r]
        verified = [r for r in accepted if r['verdict'] == 'verified']
        regression = []
        for r in reproduced:
            original = {tuple(row['args']) for row in r['baseline'] if row['passed']}
            for attempt in r['attempts']:
                if original and 'development' in attempt:
                    regression.append(all(row['passed'] for row in attempt['development']
                                          if tuple(row['args']) in original))
        def average(values):
            return mean(values) if values else None
        result.append(dict(protocol=protocol, task=task, model_digest=digest, mode=mode,
                           trials=len(runs), reproduced=len(reproduced), verified=len(verified),
                           infrastructure_errors=sum(r['verdict'] == 'infrastructure_error' for r in runs),
                           repair_rate=len(verified)/len(reproduced) if reproduced else None,
                           false_acceptance_rate=1-len(verified)/len(accepted) if accepted else None,
                           regression_free_rate=average(regression),
                           mean_attempts=average([len(r['attempts']) for r in reproduced]),
                           mean_success_seconds=average([r['seconds'] for r in verified]),
                           input_tokens=sum(c['input_tokens'] for r in runs for c in r['calls']),
                           output_tokens=sum(c['output_tokens'] for r in runs for c in r['calls'])))
    return result


if __name__ == '__main__':
    directory = Path(sys.argv[1])
    records = [json.loads(p.read_text(encoding='utf8')) for p in directory.glob('*.json')]
    print(json.dumps(summarize(records), indent=2))

