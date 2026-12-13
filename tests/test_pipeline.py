from pathlib import Path

import pytest
from hypothesis import given, strategies as st

from patchlab import __main__ as app
from patchlab.model import apply_edit
from patchlab.verifier import PUBLIC, heldout, valid_cases


@given(st.integers())
def test_split(seed):
    grading = heldout(seed)
    assert grading == heldout(seed)
    assert len(grading) == len(set(grading))
    assert set(grading).isdisjoint(PUBLIC)


def test_case_validation():
    values = [[0, 0], [1, True], [2, 3], [2, 3], [-1, 2], [1000001, 1]]
    assert valid_cases(values, {(0, 0)}) == [(2, 3)]


def test_diff():
    source = 'def gcd(a, b):\n    return b\n'
    candidate, patch = apply_edit(source, {'old': '    return b', 'new': '    return a'})
    assert candidate.endswith('    return a\n')
    assert patch.startswith('--- a/gcd.py\n+++ b/gcd.py\n')
    for invalid in ('missing', '    return b\n', '    return b\npass'):
        with pytest.raises(ValueError):
            apply_edit(source, {'old': invalid, 'new': 'pass'})


@pytest.mark.parametrize('mode', app.MODES)
def test_final_grading_never_retries(monkeypatch, mode):
    source = Path('fixtures/gcd.py').read_text()
    private = [(12345, 67890)]
    def evaluate(candidate, cases, image, task):
        return [dict(args=args, passed=candidate != source and args not in private)
                for args in cases]
    class Script:
        remaining = 2048
        def ask(self, role, instruction, context, limit):
            assert '12345' not in str(context)
            if role == 'repair':
                return dict(old='        return gcd(a % b, b)', new='        return 7')
            return {}
    monkeypatch.setattr(app, 'evaluate', evaluate)
    record = dict(attempts=[])
    app.trial(mode, source, private, Script(), record)
    assert record['verdict'] == 'false_acceptance'
    assert len(record['attempts']) == 1


def test_counterexample_persists(monkeypatch):
    source = Path('fixtures/gcd.py').read_text()
    probes = []
    def evaluate(candidate, cases, image, task):
        probes.append(list(cases))
        return [dict(args=args, passed=candidate != source and args != (17, 19)) for args in cases]
    class Script:
        remaining = 2048
        def ask(self, role, instruction, context, limit):
            if role == 'repair':
                return dict(old='        return gcd(a % b, b)', new='        return 7')
            return dict(cases=[[17, 19]]) if len(probes) == 1 else {}
    monkeypatch.setattr(app, 'evaluate', evaluate)
    record = dict(attempts=[])
    app.trial('full', source, [], Script(), record)
    assert len(record['attempts']) == 3
    assert all((17, 19) in cases for cases in probes[1:])


def test_budget_stops_before_request(monkeypatch):
    from patchlab import model
    calls = []
    def generate(path, body):
        assert body['options']['num_predict'] == 40
        return dict(eval_count=38, prompt_eval_count=4, response='{}')
    monkeypatch.setattr(model, 'api', generate)
    client = model.Model('fixture', 1, 40, calls, True)
    client.ask('reviewer', 'Review', {}, 200)
    with pytest.raises(model.BudgetExpired):
        client.ask('repair', 'Repair', {}, 200)
    assert client.remaining == 2
    assert len(calls) == 1


def test_missing_model_record_summary():
    from patchlab.summary import summarize
    record = dict(mode='single', task='gcd', attempts=[], calls=[], verdict='infrastructure_error')
    summary, = summarize([record])
    assert summary['repair_rate'] is None
    assert summary['infrastructure_errors'] == 1

def test_one_changed_line_with_context():
    source = 'if x:\n    y = 1\n'
    candidate, _ = apply_edit(source, dict(old=source.rstrip(), new='if x:\n    y = 2'))
    assert candidate == 'if x:\n    y = 2\n'
    with pytest.raises(ValueError):
        apply_edit(source, dict(old=source.rstrip(), new='if z:\n    y = 2'))
