from types import SimpleNamespace
import json
import subprocess
import sys

import pytest

from patchlab import __main__ as app
from patchlab import model
from patchlab.tasks import TASKS


@pytest.mark.parametrize('task', TASKS.values(), ids=lambda t: t.name)
def test_frozen_split_contract(task):
    split = task.heldout(20261123)
    assert len(set(split)) == 48 and set(split).isdisjoint(task.public)
    assert all(task.valid(list(args)) for args in split)
    assert split == task.heldout(20261123)


def test_parentheses_oracle_exhaustive_short_strings():
    from itertools import product
    from patchlab.tasks import balanced
    for length in range(9):
        for chars in product('()', repeat=length):
            depths = [chars[:i].count('(')-chars[:i].count(')') for i in range(length+1)]
            assert balanced(''.join(chars)) == (min(depths)>=0 and depths[-1]==0)


@pytest.mark.parametrize('response', ['[]', 'truncated{'])
def test_malformed_output_charged(monkeypatch, response):
    monkeypatch.setattr(model, 'api', lambda *args: dict(eval_count=8,prompt_eval_count=4,response=response))
    client = model.Model('stub',0,64,[],False)
    assert client.ask('repair','Fix',{},64) == {}
    assert client.remaining==56 and client.calls[0]['response']==response


def test_transport_failure_saved(monkeypatch, tmp_path):
    def fail(*args):
        raise TimeoutError('model endpoint timed out')
    monkeypatch.setattr(app,'api',fail)
    args = SimpleNamespace(task='bitcount',split_seed=1,seed=17,model='test',budget=64,cpu=True,output=tmp_path)
    assert app.run(args,'single')=='infrastructure_error'
    log = json.loads(next(tmp_path.glob('*.json')).read_text())
    assert 'TimeoutError' in log['error'] and not log['attempts']


def test_unknown_task_refused():
    result=subprocess.run([sys.executable,'-m','patchlab','--task','unknown'],capture_output=True,text=True)
    assert result.returncode==2 and 'invalid choice' in result.stderr
