"""Development-only sensitivity to redundant indentation in bounded edit responses."""
import json
from pathlib import Path
import sys
from textwrap import dedent

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from patchlab.algorithms import ALGORITHMS
from patchlab.semantic.editor import Editor
from patchlab.sprint import IMAGE
from patchlab.verifier import evaluate


def run():
    folder=ROOT/'experiments/semantic'
    output=[]
    for path in sorted((folder/'development').glob('*.json')):
        r=json.loads(path.read_text())
        if r['interface']=='statement':
            continue
        task=ALGORITHMS[r['task']]
        source=(ROOT/'fixtures'/(task.name+'.py')).read_text()
        edit=dict(r['attempts'][0]['proposal'])
        replacement=edit.get('replacement')
        if isinstance(replacement,list) and replacement and all(isinstance(s,str) and len(s.splitlines())==1 for s in replacement):
            edit['replacement']=dedent('\n'.join(replacement)).split('\n')
        result=dict(trial=path.name,interface=r['interface'],valid=False,verified=False,normalized=edit)
        try:
            code,diff=Editor(source,task.name,r['interface']).apply(edit)
        except ValueError as exc:
            result['error']=str(exc)
        else:
            result.update(valid=True,diff=diff)
            result['public']=evaluate(code,task.public,IMAGE,task)
            if all(x['passed'] for x in result['public']):
                result['grade']=evaluate(code,task.heldout(r['split_seed']),IMAGE,task)
                result['verified']=all(x['passed'] for x in result['grade'])
        output.append(result)
    (folder/'indent-sensitivity.json').write_text(json.dumps(output,indent=2))


if __name__=='__main__':
    run()
