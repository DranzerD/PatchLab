"""Classify every rejected audit proposal from its original model response."""
import argparse
from collections import Counter
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def classify(directory):
    rows=[]
    for path in sorted(directory.glob('*.json')):
        r=json.loads(path.read_text())
        source=(ROOT/'fixtures'/(r['task'].split('/')[-1]+'.py')).read_text()
        calls=[c for c in r['calls'] if c['role']=='repair']
        for i,(attempt,call) in enumerate(zip(r['attempts'],calls,strict=True),1):
            if 'error' not in attempt:
                continue
            edit=json.loads(call['response'])
            old,new=edit['old'],edit['new']
            clean_old,clean_new=old.rstrip('\r\n'),new.rstrip('\r\n')
            flags=[]
            if old!=clean_old or new!=clean_new:
                flags.append('trailing newline')
            if clean_old==clean_new:
                flags.append('unchanged edit')
            else:
                a,b=clean_old.split('\n'),clean_new.split('\n')
                if len(a)!=len(b) or sum(x!=y for x,y in zip(a,b))!=1:
                    flags.append('outside one-line scope')
            block=source.splitlines()
            lines=clean_old.splitlines()
            starts=[j for j in range(len(block)) if block[j:j+len(lines)]==lines]
            if len(starts)!=1:
                flags.append('old block not uniquely located')
            syntax=None
            if len(starts)==1:
                j=starts[0]
                try:
                    compile('\n'.join(block[:j]+clean_new.splitlines()+block[j+len(lines):]),'<candidate>','exec')
                    syntax='compiles'
                except SyntaxError as exc:
                    syntax=exc.msg
            rows.append(dict(trace=path.name,attempt=i,task=r['task'],old=old,new=new,
                             parser_error=attempt['error'],primary=flags[0],all_flags=flags,
                             syntax_after_newline_normalization=syntax))
    return dict(total=len(rows),primary=Counter(r['primary'] for r in rows),
                overlapping=Counter(f for r in rows for f in r['all_flags']),rows=rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    args.output.write_text(json.dumps(classify(ROOT/'experiments/audit/trials'),indent=2))
