"""Frozen held-out task campaign using the development-selected statement interface."""
import argparse
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import time

from langgraph.graph import StateGraph, START, END

from .__main__ import ROOT, IMAGE, MODES
from .algorithms import ALGORITHMS, key
from .edits import proposal, render
from .interfaces import DIGEST, check_model
from .model import Model, BudgetExpired
from .probes import typed_probes
from .verifier import evaluate

BUDGET=512
SPLIT=482031


@dataclass
class State:
    baseline: list = field(default_factory=list)
    feedback: dict = field(default_factory=dict)
    diagnosis: dict = field(default_factory=dict)
    probes: list = field(default_factory=list)
    candidate: str = ''
    status: str = 'rejected'


def fingerprint(value):
    return hashlib.sha256(value.encode()).hexdigest()


def graph_run(task,source,hidden,model,mode,record,*,native_tests=False,editor=None):
    view,fields,instruction=proposal(source,task.name,'statement')
    specialist=mode in ('full','no-adversary')
    limit=1 if mode=='single' else 3
    attempts=record['attempts']
    seen={}
    def reproduce(s):
        nonlocal view, fields, instruction
        rows=evaluate(source,task.public,IMAGE,task,trace=True) if editor else evaluate(source,task.public,IMAGE,task)
        if editor:
            view,fields,instruction=editor.prompt(rows)
        record['baseline']=rows
        return dict(baseline=rows,status='rejected' if any(not r['passed'] for r in rows) else 'unreproduced')

    def investigate(s):
        diagnosis=model.ask('investigator','Identify the faulty statement and explain which observation distinguishes it from a passing case.',
                            dict(contract=task.contract,function=view,**(editor.evidence(s.baseline) if editor else dict(observations=s.baseline))),96)
        return dict(diagnosis=diagnosis)

    def repair(s):
        context=dict(contract=task.contract,function=view,observations=s.baseline)
        if editor:
            context.update(editor.evidence(s.baseline))
        if s.feedback:
            context['previous_attempt']=s.feedback
        if s.diagnosis:
            context['diagnosis']=s.diagnosis
        edit=model.ask('repair',instruction,context,BUDGET,fields=fields)
        attempt=dict(proposal=edit,valid=False)
        attempts.append(attempt)
        try:
            candidate,diff=editor.apply(edit) if editor else render(source,task.name,edit,'statement')
        except ValueError as exc:
            attempt['validation_error']=str(exc)
            return dict(candidate='',feedback=dict(proposal=edit,validation_error=str(exc)))
        attempt.update(valid=True,diff=diff)
        if candidate in seen:
            attempt['duplicate_of']=seen[candidate]
            return dict(candidate='',status='duplicate_stop')
        seen[candidate]=len(attempts)
        return dict(candidate=candidate)

    def verify(s):
        rows=evaluate(s.candidate,list(task.public)+s.probes,IMAGE,task,trace=True) if editor else evaluate(s.candidate,list(task.public)+s.probes,IMAGE,task)
        attempts[-1]['development']=rows
        failed=[r for r in rows if not r['passed']]
        return dict(status='failed' if failed else 'development_pass',
                    feedback=dict(proposal=attempts[-1]['proposal'],failures=failed[:3]))

    def test(s):
        context=dict(contract=task.contract,patch=attempts[-1]['diff'],already_tested=list(task.public)+s.probes)
        if native_tests:
            candidates=typed_probes(model,source,task,context)
        else:
            reply=model.ask('tester','Propose up to four new challenging in-domain argument lists. Each item must be a string containing one JSON array.',
                            context,128,fields={'cases':dict(type='array',maxItems=4,items=dict(type='string',maxLength=160))})
            candidates=[]
            values=reply.get('cases',[])
            for value in values[:4] if isinstance(values,list) else []:
                try:
                    candidates.append(json.loads(value))
                except (ValueError,TypeError):
                    continue
        excluded={key(x) for x in list(task.public)+hidden+s.probes}
        additions=[]
        for args in candidates:
            if task.valid(args) and key(args) not in excluded:
                additions.append(args)
                excluded.add(key(args))
        rows=evaluate(s.candidate,additions,IMAGE,task) if additions else []
        attempts[-1].update(generated_cases=additions,generated_results=rows)
        failed=[r for r in rows if not r['passed']]
        return dict(probes=s.probes+additions,status='generated_failure' if failed else 'development_pass',
                    feedback=dict(proposal=attempts[-1]['proposal'],failures=failed[:3]))

    def review(s):
        advice=model.ask('reviewer','Explain why this specific edit failed. Recommend a different correction using the observed mismatch.',
                         dict(contract=task.contract,diff=attempts[-1]['diff'],evidence=s.feedback),80)
        attempts[-1]['review']=advice
        return dict(feedback={**s.feedback,'review':advice})

    def grade(s):
        rows=evaluate(s.candidate,hidden,IMAGE,task)
        record['heldout']=rows
        return dict(status='verified' if all(r['passed'] for r in rows) else 'false_acceptance')

    def retry(s):
        if s.status=='duplicate_stop' or len(attempts)>=limit or model.remaining<32:
            return END
        return 'repair'

    def after_tests(s):
        if s.status=='development_pass':
            return 'grade'
        if retry(s)!=END and specialist and model.remaining>=160:
            return 'review'
        return retry(s)

    g=StateGraph(State)
    for node in (reproduce,investigate,repair,verify,test,review,grade):
        g.add_node(node.__name__,node)
    g.add_edge(START,'reproduce')
    g.add_conditional_edges('reproduce',lambda s: END if s.status=='unreproduced' else ('investigate' if specialist else 'repair'))
    g.add_edge('investigate','repair')
    g.add_conditional_edges('repair',lambda s:'verify' if s.candidate else retry(s))
    g.add_conditional_edges('verify',lambda s:'test' if s.status=='development_pass' and mode=='full' and model.remaining>=32 else after_tests(s))
    g.add_conditional_edges('test',after_tests)
    g.add_edge('review','repair')
    g.add_edge('grade',END)
    result=g.compile().invoke(State())
    status=result['status']
    record['verdict']=status if status in ('verified','false_acceptance','unreproduced','duplicate_stop') else 'rejected'
    record['remaining_tokens']=model.remaining


def run(output,name,seed,mode,*,native_tests=False):
    task=ALGORITHMS[name]
    source=(ROOT/'fixtures'/(name+'.py')).read_text()
    hidden=task.heldout(SPLIT)
    record=dict(protocol='sprint-typed-tests-v1' if native_tests else 'sprint-v1',task='quixbugs/'+name,category=task.category,seed=seed,mode=mode,
                model='qwen3:4b',model_digest=DIGEST,output_budget=BUDGET,image=IMAGE,split_seed=SPLIT,
                split_sha256=fingerprint(json.dumps(hidden)),source_sha256=fingerprint(source),
                calls=[],attempts=[],verdict='rejected')
    record['code_sha256']=hashlib.sha256(b''.join(p.read_bytes() for p in sorted(Path(__file__).parent.glob('*.py')))).hexdigest()
    start=time.monotonic()
    try:
        graph_run(task,source,hidden,Model('qwen3:4b',seed,BUDGET,record['calls'],False),mode,record,native_tests=native_tests)
    except BudgetExpired:
        record['verdict']='budget_exhausted'
    except Exception as exc:
        record.update(verdict='infrastructure_error',error=repr(exc))
    record['seconds']=round(time.monotonic()-start,3)
    path=output/f'{name}-{seed}-{mode}.json'
    if record['verdict']=='verified':
        path.with_suffix('.patch').write_bytes(record['attempts'][-1]['diff'].encode())
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(record,indent=2))
    tmp.replace(path)
    print(path.stem,record['verdict'],record.get('error',''),flush=True)
    return record


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--task',choices=ALGORITHMS)
    parser.add_argument('--mode',choices=MODES)
    parser.add_argument('--typed-tests',action='store_true',help='Use native JSON argument fields in full mode')
    parser.add_argument('--seed',type=int,default=17)
    args=parser.parse_args()
    if args.typed_tests and args.mode!='full':
        parser.error('--typed-tests requires --mode full')
    check_model()
    args.output.mkdir(parents=True,exist_ok=True)
    if any(args.output.glob('*.json')):
        parser.error('Choose a fresh trial directory')
    for i,name in enumerate(sorted(ALGORITHMS)):
        if args.task and args.task!=name:
            continue
        seeds=[args.seed] if args.task or args.mode or i>=4 else [args.seed,29]
        for j,seed in enumerate(seeds):
            shift=(i+j)%4
            for mode in ([args.mode] if args.mode else MODES[shift:]+MODES[:shift]):
                record=run(args.output,name,seed,mode,native_tests=args.typed_tests)
                if record['verdict']=='infrastructure_error':
                    raise SystemExit(1)


if __name__=='__main__':
    main()
