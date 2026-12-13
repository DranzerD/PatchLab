"""Run a registered QuixBugs task with local inference and a trusted host-side grader."""
import argparse
import hashlib
import json
from pathlib import Path
import time
import uuid

from langgraph.graph import END, START, StateGraph

from .model import BudgetExpired, Model, api, apply_edit
from .tasks import TASKS
from .verifier import DEFAULT, evaluate, valid_cases

ROOT = Path(__file__).resolve().parents[1]
IMAGE = 'python@sha256:7fbad8e4652eae0186429a6f26cf5b23e27e8c6fd7ac4d0cfd7a6988cdeea1e1'
MODES = ('single', 'feedback', 'full', 'no-adversary')


def trial(mode, source, hidden, model, log, task=DEFAULT):
    cases = list(task.public)
    specialist = mode in ('full', 'no-adversary')
    limit = 1 if mode == 'single' else 3

    def reproduce(s):
        rows = evaluate(source, task.public, IMAGE, task)
        log['baseline'] = rows
        return dict(feedback=[r for r in rows if not r['passed']], diagnosis={})

    def investigate(s):
        s['diagnosis'] = model.ask('investigator', 'Identify the faulty line and explain the failure as JSON.',
                                   dict(source=source, failures=s['feedback']), 200)
        return s

    def repair(s):
        attempt = {}
        previous = log['attempts'][-1].get('diff', '') if log['attempts'] else ''
        context = dict(source=source, feedback=s['feedback'], diagnosis=s['diagnosis'])
        if previous:
            context['previous_unsuccessful_diff'] = previous
        edit = model.ask('repair', f'Fix {task.name}: {task.contract}. Return JSON with old and new '
                         'containing the exact complete lines including leading spaces, and explanation. '
                         'Replace one line only.', context, model.remaining if mode == 'single' else 1024)
        log['attempts'].append(attempt)
        try:
            s['candidate'], attempt['diff'] = apply_edit(source, edit, task.name)
            attempt['explanation'] = edit.get('explanation', '')
        except ValueError as exc:
            s['candidate'] = ''
            s['feedback'] = str(exc)
            attempt['error'] = str(exc)
        return s

    def generate(s):
        reply = model.ask('tester', f'Return JSON with cases, up to 12 argument lists probing {task.contract}.', dict(source=s['candidate']), 300)
        additions = valid_cases(reply.get('cases'), set(hidden) | set(cases), task)
        cases.extend(additions)
        log['attempts'][-1]['generated_cases'] = additions
        return s

    def verify(s):
        rows = evaluate(s['candidate'], cases, IMAGE, task)
        log['attempts'][-1]['development'] = rows
        s['feedback'] = [r for r in rows if not r['passed']]
        s['passed'] = not s['feedback']
        return s

    def review(s):
        review = model.ask('reviewer', 'Return a short JSON review of regression risk and unnecessary edits.',
                           dict(diff=log['attempts'][-1]['diff'], failures=s['feedback']), 200)
        log['attempts'][-1]['review'] = review
        s['feedback'] = dict(failures=s['feedback'], review=review)
        return s

    def grade(s):
        log['heldout'] = evaluate(s['candidate'], hidden, IMAGE, task)
        log['verdict'] = 'verified' if all(r['passed'] for r in log['heldout']) else 'false_acceptance'
        return s

    def retry(s):
        return 'repair' if len(log['attempts']) < limit else END

    def after_repair(s):
        if not s['candidate']:
            return retry(s)
        return 'generate' if mode == 'full' else 'verify'

    def decide(s):
        return 'grade' if s['passed'] else retry(s)

    graph = StateGraph(dict)
    for fn in (reproduce, investigate, repair, generate, verify, review, grade):
        graph.add_node(fn.__name__, fn)
    graph.add_edge(START, 'reproduce')
    graph.add_conditional_edges('reproduce', lambda s: ('investigate' if specialist else 'repair')
                                if s['feedback'] else END)
    graph.add_edge('investigate', 'repair')
    graph.add_conditional_edges('repair', after_repair)
    graph.add_edge('generate', 'verify')
    graph.add_conditional_edges('verify', lambda s: 'review' if specialist and not s['passed'] and retry(s) != END else decide(s))
    graph.add_conditional_edges('review', decide)
    graph.add_edge('grade', END)
    graph.compile().invoke({})
    if not log['attempts']:
        log['verdict'] = 'unreproduced'


def run(args, mode):
    task = TASKS[args.task]
    source = (ROOT / 'fixtures' / (task.name + '.py')).read_text(encoding='utf8')
    hidden = task.heldout(args.split_seed)
    started = time.monotonic()
    log = dict(task='quixbugs/' + task.name, category=task.category, split_seed=args.split_seed,
               split_sha256=hashlib.sha256(json.dumps(hidden).encode()).hexdigest(), source_sha256=hashlib.sha256(source.encode()).hexdigest(),
               mode=mode, model=args.model, seed=args.seed, cpu=args.cpu, image=IMAGE,
               output_budget=args.budget, attempts=[], calls=[], verdict='rejected')
    log['protocol'] = 'audit-v1'
    log['code_sha256'] = hashlib.sha256(b''.join(p.read_bytes() for p in sorted(Path(__file__).parent.glob('*.py')))).hexdigest()
    try:
        log['model_digest'] = next((m['digest'] for m in api('tags')['models'] if m['name'] == args.model), None)
        if not log['model_digest']:
            raise RuntimeError(f'Local Ollama model unavailable: {args.model}')
        model = Model(args.model, args.seed, args.budget, log['calls'], args.cpu, task)
        trial(mode, source, hidden, model, log, task)
    except BudgetExpired:
        log['verdict'] = 'budget_exhausted'
    except Exception as exc:
        log.update(verdict='infrastructure_error', error=f'{type(exc).__name__}: {exc}')
    log['seconds'] = round(time.monotonic() - started, 3)
    args.output.mkdir(parents=True, exist_ok=True)
    path = args.output / f'{mode}-{uuid.uuid4().hex}.json'
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(log, indent=2), encoding='utf8')
    temp.replace(path)
    if log['verdict'] == 'verified':
        path.with_suffix('.patch').write_bytes(log['attempts'][-1]['diff'].encode('utf8'))
    print(mode, log['verdict'], log.get('error', ''), path, flush=True)
    return log['verdict']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=(*MODES, 'all'), default='full')
    parser.add_argument('--task', choices=TASKS, default='gcd')
    parser.add_argument('--split-seed', type=int, default=20261123)
    parser.add_argument('--model', default='qwen3:4b')
    parser.add_argument('--cpu', action='store_true')
    parser.add_argument('--budget', type=int, default=2048)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--output', type=Path, default=Path('runs'))
    args = parser.parse_args()
    results = [run(args, m) for m in (MODES if args.mode == 'all' else [args.mode])]
    raise SystemExit(int('infrastructure_error' in results))


if __name__ == '__main__':
    main()



