"""Evidence-led ledger for every unsuccessful proposal in the preceding sprint."""
from collections import Counter
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

# Retrospective source/trace review. Alternative correct sites may exist.
SITES={
 'bucketsort':('replacement logic','Editing the enumeration loop dropped its count binding.'),
 'find_first_in_sorted':('wrong statement selection','Swapping two integer equality operands preserves the test and leaves the stalled bounds unchanged.'),
 'find_in_sorted':('wrong statement selection','Shortening the initial half-open range leaves recursive progress on the upper branch unresolved.'),
 'get_factors':('wrong statement selection','Duplicates the trial factor; unchanged terminal return omits the remaining prime. Its stripped text is ambiguous.'),
 'lcs_length':('replacement logic','Changes the DP representation to nested indexing; the Counter holds scalar values under tuple keys.'),
 'lis':('wrong statement selection','Changes prefix selection/update conditions while the stored longest length can still decrease.'),
 'max_sublist_sum':('wrong statement selection','Guarding the maximum update leaves negative prefixes in the running sum.'),
 'mergesort':('wrong statement selection','The failing singleton never reaches merging. Editing the exhausted-list tail cannot terminate recursion.'),
 'next_permutation':('wrong statement selection','Extra copying after the comparison does not change which successor is selected.'),
 'possible_change':('wrong statement selection','Changing recursion leaves the destructuring of an empty positive-total coin list unguarded.'),
 'powerset':('replacement logic','Changing the subset-producing return fails to enumerate all subsets that omit the head.'),
 'kth':('wrong statement selection','Changing partition counts leaves the upper recursive call with the original absolute rank.'),
}


def reason(name,attempt):
    err=attempt.get('validation_error',attempt.get('error',''))
    if not attempt.get('valid'):
        return 'validation / format',err
    old=[s[1:] for s in attempt['diff'].splitlines() if s.startswith('-') and not s.startswith('---')][0].strip()
    if name=='kth' and old=='return kth(above, k)':
        return 'replacement logic','Returns the rank directly instead of an input element.'
    if name=='max_sublist_sum' and old.startswith('max_ending_here'):
        return 'replacement logic','The modified accumulator references an unbound name.'
    if name=='mergesort' and old=='return arr':
        return 'wrong statement selection','The empty-list case already passed; singleton recursion remains unchanged.'
    return SITES[name]


def analyze():
    rows=[]
    for directory in ['trials','typed-tests','interfaces','interface-controls']:
        for p in sorted((ROOT/'experiments/sprint'/directory).glob('*.json')):
            r=json.loads(p.read_text())
            attempts=r.get('attempts',[r])
            for i,a in enumerate(attempts):
                if r.get('verdict')=='verified' and i==len(attempts)-1 or a.get('verified'):
                    continue
                task=r['task'].split('/')[-1]
                if a.get('infrastructure_error'):
                    category,detail='infrastructure','Ollama returned no proposal.'
                else:
                    category,detail=reason(task,a)
                flags=[]
                if task in ('find_first_in_sorted','next_permutation') and category=='wrong statement selection':
                    flags.append('semantically redundant reasoning')
                if category=='wrong statement selection' and task in ('find_in_sorted','mergesort','possible_change'):
                    flags.append('prior feedback lacked source-frame location')
                if 'duplicate_of' in a:
                    flags.append('repeat of previously rejected candidate')
                if task in ('get_factors','possible_change') and category=='wrong statement selection':
                    flags.append('representation or missing boundary handling')
                error=a.get('validation_error',a.get('error',''))
                edit=a.get('proposal') or {}
                if not edit and r.get('calls'):
                    try:
                        edit=json.loads(r['calls'][-1]['response'])
                    except ValueError:
                        pass
                if '\n' in str(edit.get('corrected_statement','')).strip():
                    flags.append('multiline output outside statement interface')
                if a.get('heldout') and not a.get('verified'):
                    flags.append('visible suite insufficient')
                evidence=next((x for x in a.get('development',[]) if not x['passed']),None)
                if not evidence and 'duplicate_of' in a:
                    evidence=next((x for x in attempts[a['duplicate_of']-1].get('development',[]) if not x['passed']),None)
                if not evidence:
                    evidence=next((x for x in a.get('heldout',[]) if not x['passed']),None)
                rows.append(dict(trace=f'{directory}/{p.name}',attempt=i+1,task=task,
                                 category=category,assessment=detail,validation_error=error,
                                 proposal=edit,diff=a.get('diff'),evidence=evidence,flags=flags))
    return dict(counts=Counter(r['category'] for r in rows),flags=Counter(f for r in rows for f in r['flags']),rows=rows)


if __name__=='__main__':
    result=analyze()
    (ROOT/'experiments/semantic/failure-ledger.json').write_text(json.dumps(result,indent=2))
    print(result['counts'],result['flags'])
