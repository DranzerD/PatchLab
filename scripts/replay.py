"""Re-apply each verified patch using Git and replay its final grade in Docker."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from patchlab.__main__ import IMAGE
from patchlab.tasks import TASKS
from patchlab.algorithms import ALGORITHMS
from patchlab.verifier import evaluate
from patchlab.semantic.cases import FRESH


def replay(path):
    record = json.loads(path.read_text())
    name = record['task'].split('/')[-1]
    directory = ROOT/'fixtures'
    if 'source_hash' in record and 'interface' in record:
        registry = FRESH if name in FRESH else ALGORITHMS
        if name in FRESH:
            directory = directory/'semantic'
    else:
        registry = ALGORITHMS if record['protocol'] in ('sprint-v1','sprint-typed-tests-v1') else TASKS
    task = registry[name]
    fixture = directory/(task.name+'.py')
    if hashlib.sha256(fixture.read_text(encoding='utf8').encode()).hexdigest()!=record.get('source_sha256',record.get('source_hash')):
        raise ValueError('Source fingerprint mismatch')
    hidden = task.heldout(record['split_seed'])
    if hashlib.sha256(json.dumps(hidden).encode()).hexdigest()!=record.get('split_sha256',record.get('split_hash')):
        raise ValueError('Hidden split fingerprint mismatch')
    if record['image'] != IMAGE:
        raise ValueError('Sandbox image mismatch')
    patch = path.with_suffix('.patch')
    if patch.read_bytes() != record['attempts'][-1]['diff'].encode():
        raise ValueError('Patch artifact differs from final trace')
    with tempfile.TemporaryDirectory() as folder:
        dest = Path(folder) / fixture.name
        shutil.copyfile(fixture,dest)
        subprocess.run(['git','apply',str(patch.resolve())],cwd=folder,check=True)
        rows = evaluate(dest.read_text(encoding='utf8'),hidden,IMAGE,task)
    return dict(trial=path.name,task=task.name,passed=sum(r['passed'] for r in rows),total=len(rows))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    results=[replay(p) for p in sorted(args.directory.glob('*.json'))
             if json.loads(p.read_text())['verdict']=='verified']
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results,indent=2)+'\n')
    print(f'Replayed {len(results)} patches')
    raise SystemExit(int(not results or any(r['passed']!=r['total'] for r in results)))

