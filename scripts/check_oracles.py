"""Check the trusted sprint oracles using vendored upstream examples, outside model context."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from patchlab.algorithms import ALGORITHMS


def check():
    result={}
    for name,task in ALGORITHMS.items():
        path=ROOT/'experiments/sprint/oracle-vectors'/(name+'.json')
        data=[json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        checked=0
        mismatches=[]
        for args,answer in data:
            if not task.valid(args):
                continue
            expected=task.oracle(*args)
            checked+=1
            if not task.matches(args,answer,expected):
                mismatches.append(dict(args=args,upstream=answer,oracle=expected))
        result[name]=dict(total=len(data),in_domain=checked,mismatches=mismatches)
    return result


if __name__=='__main__':
    result=check()
    print(json.dumps(result,indent=2))
    raise SystemExit(int(any(r['mismatches'] for r in result.values())))
