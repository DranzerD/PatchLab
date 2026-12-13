import difflib
import json
import urllib.request
import time

from .tasks import TASKS

BASE = 'http://127.0.0.1:11434/api/'


def api(path, body=None):
    data = None if body is None else json.dumps(body).encode()
    with urllib.request.urlopen(BASE + path, data=data, timeout=180) as response:
        return json.load(response)


class BudgetExpired(Exception):
    pass


class Model:
    def __init__(self, name, seed, budget, calls, cpu, task=TASKS['gcd']):
        self.task = task
        self.name, self.seed, self.remaining = name, seed, budget
        self.calls, self.cpu = calls, cpu

    def ask(self, role, instruction, context, limit, *, fields=None):
        cap = min(self.remaining, limit)
        if cap < 32:
            raise BudgetExpired()
        prompt = instruction + '\n' + json.dumps(context)
        options = dict(seed=self.seed, temperature=0, num_predict=cap, num_ctx=4096)
        if self.cpu:
            options['num_gpu'] = 0
        if fields is not None:
            properties = fields
        elif role == 'tester':
            scalar = 'string' if self.task.strings else 'integer'
            pair = dict(type='array', minItems=self.task.arity, maxItems=self.task.arity, items=dict(type=scalar))
            properties = {'cases': dict(type='array', maxItems=12, items=pair)}
        else:
            fields = ('old', 'new', 'explanation') if role == 'repair' else ('assessment',)
            properties = {field: {'type': 'string', 'maxLength': 240} for field in fields}
        schema = dict(type='object', properties=properties, required=list(properties), additionalProperties=False)
        started = time.monotonic()
        response = api('generate', dict(model=self.name, prompt=prompt, options=options,
                                        format=schema, think=False, stream=False))
        used = response['eval_count']
        self.remaining -= used
        self.calls.append(dict(role=role, seconds=round(time.monotonic()-started, 3), cap=cap, prompt=prompt, response=response['response'],
                               input_tokens=response['prompt_eval_count'], output_tokens=used))
        try:
            obj = json.loads(response['response'])
        except ValueError:
            return {}
        return obj if isinstance(obj, dict) else {}


def apply_edit(source, edit, name='gcd'):
    """Constrain the pilot to the benchmark's single-line repair class."""
    old, new = edit.get('old'), edit.get('new')
    if not all(isinstance(s, str) and s and not s.endswith('\n') and '\r' not in s
               for s in (old, new)):
        raise ValueError('Supply exact source lines including indentation')
    before, after = old.split('\n'), new.split('\n')
    if len(before) != len(after) or sum(a != b for a, b in zip(before, after)) != 1:
        raise ValueError('Change exactly one line. Matching context is optional.')
    lines = source.splitlines(keepends=True)
    block = [line + '\n' for line in before]
    starts = [i for i in range(len(lines)) if lines[i:i + len(block)] == block]
    if len(starts) != 1:
        raise ValueError('The old text must match exactly once, including indentation')
    start = starts[0]
    lines[start:start + len(before)] = [line + '\n' for line in after]
    diff = ''.join(difflib.unified_diff(source.splitlines(True), lines, f'a/{name}.py', f'b/{name}.py'))
    return ''.join(lines), diff
