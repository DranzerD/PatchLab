import ast
import os
from pathlib import Path

import pytest

from patchlab.semantic.cases import FRESH,wraps
from patchlab.semantic.editor import Editor,score_lines
from patchlab.semantic.mutate import changes
from patchlab.sprint import IMAGE
from patchlab.verifier import evaluate

SOURCE='def f(a):\n    if a:\n        return 0\n    return 0\n'


def test_address_preserves_duplicate_statements():
    editor=Editor(SOURCE,'f','line')
    candidate,diff=editor.apply(dict(location='4',replacement=['return 1']))
    assert candidate.splitlines()[2]=='        return 0' and '+    return 1' in diff


def test_block_keeps_local_scope_and_signature():
    editor=Editor(SOURCE,'f','block')
    candidate,_=editor.apply(dict(location='4',replacement=['if a is None:','    return 1','return 2']))
    assert len(ast.parse(candidate).body)==1
    for bad in (['return ('],['return 1\nprint(1)'],['return 1']*4):
        with pytest.raises(ValueError):
            editor.apply(dict(location='4',replacement=bad))
    with pytest.raises(ValueError):
        editor.apply(dict(location='1',replacement=['pass']))


def test_spectrum_and_deterministic_mutation():
    rows=[dict(passed=False,lines=[2,3]),dict(passed=True,lines=[2,4])]
    assert score_lines(rows)[3]>score_lines(rows)[2]
    assert 4 not in score_lines(rows)
    mutants=list(changes(SOURCE,'f',rows))
    assert mutants and len({m[0] for m in mutants})==len(mutants)


@pytest.mark.parametrize('task',FRESH.values(),ids=lambda t:t.name)
def test_case_domains_and_oracles(task):
    cases=task.heldout(81263)
    assert len(cases)==24 and cases==task.heldout(81263)
    for args in cases:
        assert args not in task.public
        assert task.valid(args) and task.matches(args,task.oracle(*args),task.oracle(*args))


@pytest.mark.parametrize('name,args,want',[
    ('fractional',['-2.75'],'-2 3/4'),('fractional',['-0.125'],'-1/8'),
    ('natural_list',[[]],''),('natural_list',[['x','y']],'x and y'),
    ('knapsack',[3,[[3,4],[1,2],[2,3]]],5),('next_palindrome',[[9,9,9]],[1,0,0,1]),
    ('subsequences',[1,4,2],[[1,2],[1,3],[2,3]]),('kheapsort',[[2,1,3],1],[1,2,3]),
    ('hanoi',[2,1,3],[[1,2],[1,3],[2,3]])])
def test_known_results(name,args,want):
    task=FRESH[name]
    assert task.matches(args,want,task.oracle(*args))


def test_wrap_multiple_legal_answers():
    task=FRESH['wrap']
    assert task.matches(['a bc',2],['a ','bc'],wraps('a bc',2))
    assert not task.matches(['a bc',2],['a',' b','c'],wraps('a bc',2))


@pytest.mark.skipif(os.getenv('PATCHLAB_DOCKER_TESTS')!='1',reason='requires Docker')
def test_exception_frame_and_mutable_inputs_isolated():
    task=FRESH['natural_list']
    source=Path('fixtures/semantic/natural_list.py').read_text()
    rows=evaluate(source,task.public,IMAGE,task,trace=True)
    failure=rows[0]
    assert failure['actual']['error']=='IndexError'
    assert failure['actual']['frames'][-1][1] in failure['lines']
    assert 'frames' not in rows[1]

def test_unavailable_engine_is_not_graded_as_candidate_failure(monkeypatch):
    import sys
    from subprocess import CompletedProcess
    from patchlab import verifier

    def offline(command, **kwargs):
        assert command[:2] == ['docker', 'info']
        return CompletedProcess(command, 1, b'', b'engine unavailable')

    monkeypatch.setattr(verifier.subprocess, 'run', offline)
    with pytest.raises(RuntimeError, match='Docker engine unavailable'):
        verifier.execute([sys.executable, '-c', 'raise SystemExit(1)'], b'', 'unused')
