import json
import os
from pathlib import Path

import pytest

from patchlab.algorithms import ALGORITHMS, key
from patchlab.edits import proposal, render
from patchlab.sprint import graph_run, SPLIT

SOURCE='def sample(n):\n    if n:\n        return n\n    return 0\n'


@pytest.mark.parametrize('interface,reply',[
    ('legacy',{'old':'        return n','new':'        return -n'}),
    ('indexed',{'line':3,'replacement':'        return -n'}),
    ('function',{'function':SOURCE.replace('return n','return -n')}),
    ('statement',{'original_statement':'return n','corrected_statement':'return -n\n'}),
])
def test_same_edit_constraint(interface,reply):
    candidate,diff=render(SOURCE,'sample',reply,interface)
    assert candidate==SOURCE.replace('return n','return -n')
    assert diff.splitlines()[0]=='--- a/sample.py'


@pytest.mark.parametrize('reply',[
    {'original_statement':'return n','corrected_statement':'return n # cosmetic'},
    {'original_statement':'return n','corrected_statement':'return ('},
    {'original_statement':'else:','corrected_statement':'return 4'},
    {'original_statement':'return n','corrected_statement':'return 1\nprint(1)'},
])
def test_invalid_statement_never_executes(reply):
    with pytest.raises(ValueError):
        render(SOURCE,'sample',reply,'statement')


def test_ambiguous_line_excluded():
    src=SOURCE.replace('return 0','return n')
    fields=proposal(src,'sample','statement')[1]
    assert 'return n' not in fields['original_statement']['enum']
    with pytest.raises(ValueError):
        render(src,'sample',dict(original_statement='return n',corrected_statement='return 1'),'statement')


@pytest.mark.parametrize('task',ALGORITHMS.values(),ids=lambda t:t.name)
def test_domain_and_split(task):
    hidden=task.heldout(SPLIT)
    assert len(hidden)==(9 if task.name=='pascal' else 32)
    assert all(task.valid(args) for args in task.public+hidden)
    assert len({key(x) for x in hidden})==len(hidden)
    assert not {key(x) for x in task.public}.intersection(map(key,hidden))
    for args in hidden:
        expected=task.oracle(*args)
        assert task.matches(args,expected,expected)


@pytest.mark.parametrize('name,args,value',[
 ('bucketsort',[[2,0,2],3],[0,2,2]),('find_first_in_sorted',[[1,1,2],1],0),
 ('find_in_sorted',[[1,1,2],1],1),('get_factors',[18],[2,3,3]),('kth',[[3,1,1],1],1),
 ('lcs_length',['abac','zaba'],3),('levenshtein',['kitten','sitten'],1),('lis',[[4,1,5,3,7,6,2]],3),
 ('max_sublist_sum',[[-3,4,-1,2]],5),('mergesort',[[3,2,2]],[2,2,3]),
 ('next_permutation',[[3,2,4,1]],[3,4,1,2]),('pascal',[3],[[1],[1,1],[1,2,1]]),
 ('possible_change',[[1,2,5],5],4),('powerset',[[1,2]],[[2,1],[1],[2],[]]),
 ('quicksort',[[1,1,2]],[1,1,2]),('sieve',[10],[2,3,5,7]),('to_base',[31,16],'1F')])
def test_known_independent_examples(name,args,value):
    task=ALGORITHMS[name]
    assert task.matches(args,value,task.oracle(*args))


def test_type_sensitive_nested_results():
    assert not ALGORITHMS['bucketsort'].matches([[1],2],[True],[1])
    assert not ALGORITHMS['powerset'].matches([[1]],[[],[True]],[[],[1]])
    assert not ALGORITHMS['find_in_sorted'].matches([[0],0],False,0)


@pytest.mark.skipif(os.getenv('PATCHLAB_DOCKER_TESTS')!='1',reason='requires Docker')
def test_new_counterexample_routes_to_retry():
    class Script:
        remaining=512
        repairs=0
        def ask(self,role,instruction,context,limit,**kwargs):
            if role=='repair':
                self.repairs+=1
                if self.repairs==2:
                    assert context['previous_attempt']['failures'][0]['args']==[[4,0],5]
                    assert context['observations']
                expr='counts if len(arr)!=2 or k==2 else arr' if self.repairs==1 else 'counts'
                return dict(original_statement='for i, count in enumerate(arr):',
                            corrected_statement=f'for i, count in enumerate({expr}):')
            if role=='tester':
                return dict(cases=[json.dumps([[4,0],5])])
            return dict(assessment='Inspect the loop iterable.')
    task=ALGORITHMS['bucketsort']
    record=dict(attempts=[])
    graph_run(task,Path('fixtures/bucketsort.py').read_text(),[[[3,0],4]],Script(),'full',record)
    assert record['verdict']=='verified'
    assert len(record['attempts'])==2
    assert not record['attempts'][0]['generated_results'][0]['passed']
    assert record['attempts'][1]['development'][-1]['args']==[[4,0],5]

def test_typed_test_arguments_keep_order_and_types():
    from patchlab.probes import typed_probes
    task=ALGORITHMS['bucketsort']
    class Model:
        def ask(self,role,instruction,context,limit,*,fields):
            assert fields['cases']['items']['properties']['arr']['type']=='array'
            return dict(cases=[dict(k=4,arr=[3,1]),dict(k=3),dict(arr=[],k=4,extra=1)])
    assert typed_probes(Model(),Path('fixtures/bucketsort.py').read_text(),task,{})==[[[3,1],4]]
