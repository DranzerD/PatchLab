"""Post-campaign diagnostic: does the locked grade distinguish the original program?"""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from patchlab.semantic.cases import FRESH
from patchlab.sprint import IMAGE
from patchlab.verifier import evaluate


def check():
    result={}
    for name, task in FRESH.items():
        source=(ROOT/'fixtures/semantic'/(name+'.py')).read_text(encoding='utf8')
        rows=evaluate(source,task.heldout(81263),IMAGE,task)
        result[name]=dict(failing=sum(not r['passed'] for r in rows),total=len(rows),cases=rows)
    return result


if __name__=='__main__':
    (ROOT/'experiments/semantic/originals-private.json').write_text(json.dumps(check(),indent=2))
