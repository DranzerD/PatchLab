"""Opt-in live Docker integration tests. No model calls or candidate imports on the host."""
import os

import pytest

from patchlab import __main__ as app
from patchlab.tasks import TASKS
from patchlab.verifier import evaluate

pytestmark = pytest.mark.skipif(os.getenv('PATCHLAB_DOCKER_TESTS') != '1',
                                reason='set PATCHLAB_DOCKER_TESTS=1 for isolated Docker checks')


def test_timeout_is_per_input():
    rows = evaluate((app.ROOT/'fixtures/bitcount.py').read_text(), [(1,), (0,)], app.IMAGE, TASKS['bitcount'])
    assert rows[0]['actual'] == 'TimeoutError'
    assert rows[1]['passed']


def test_wrong_return_type():
    rows = evaluate('def is_valid_parenthesization(s): return 1', [('',)], app.IMAGE,
                    TASKS['is_valid_parenthesization'])
    assert rows[0]['actual'] == 1 and not rows[0]['passed']


@pytest.mark.parametrize('source', ['syntax error!', 'print("x"*50000)', 'while True: pass'])
def test_worker_failure_never_passes(source):
    assert not evaluate(source, [(1, 1)], app.IMAGE)[0]['passed']


def test_container_settings():
    source = """import os, socket
def gcd(a,b):
    assert os.getuid()==65534
    assert list(socket.if_nameindex()) == [(1, 'lo')]
    assert os.statvfs('/').f_flag & os.ST_RDONLY
    assert not os.path.exists('/var/run/docker.sock')
    return a
"""
    assert evaluate(source, [(7, 0)], app.IMAGE)[0]['passed']


def test_reject_regression_then_fix_and_grade():
    class Model:
        remaining = 2048
        def __init__(self):
            self.repairs = 0
        def ask(self, role, instruction, context, limit):
            if role != 'repair':
                return {}
            if self.repairs:
                assert any(tuple(row['args']) == (7, 0) for row in context['feedback'])
            self.repairs += 1
            if self.repairs == 1:
                return dict(old='        return a', new='        return 0')
            return dict(old='        return gcd(a % b, b)', new='        return gcd(b, a % b)')
    record = dict(attempts=[])
    app.trial('feedback', (app.ROOT/'fixtures/gcd.py').read_text(), [(57,19)], Model(), record)
    assert record['verdict']=='verified' and len(record['attempts'])==2


def test_generated_case_rejects_publicly_passing_patch():
    class Model:
        remaining = 2048
        def ask(self, role, instruction, context, limit):
            if role == 'tester':
                return dict(cases=[[17, 19]])
            if role == 'repair':
                return dict(old='        return gcd(a % b, b)',
                            new='        return {(35,21):7,(0,9):9,(18,12):6}.get((a,b),0)')
            return {}
    record = dict(attempts=[], verdict='rejected')
    app.trial('full', (app.ROOT/'fixtures/gcd.py').read_text(), [(57,19)], Model(), record)
    assert record['verdict']=='rejected' and len(record['attempts'])==3
    for attempt in record['attempts']:
        assert [tuple(row['args']) for row in attempt['development'] if not row['passed']]==[(17,19)]
    assert 'heldout' not in record


def test_hidden_grader_rejects_overfit_candidate():
    class Model:
        remaining = 2048
        def ask(self, *args):
            return dict(old='        return gcd(a % b, b)',
                        new='        return {(35,21):7,(0,9):9,(18,12):6}.get((a,b),0)')
    record = dict(attempts=[])
    app.trial('single', (app.ROOT/'fixtures/gcd.py').read_text(), [(57,19)], Model(), record)
    assert record['verdict']=='false_acceptance'
