"""Host owns oracles. Only Docker executes fixture or model-generated code."""
import json
import subprocess
import threading
import uuid

from .tasks import TASKS

DEFAULT = TASKS['gcd']
PUBLIC = list(DEFAULT.public)
heldout = DEFAULT.heldout
WORKER = """
import json, signal, sys
source, name, cases, structured, tracing, adapter = json.load(sys.stdin)
def supported(x):
    if type(x) is list:
        return len(x)<=256 and all(supported(v) for v in x)
    return type(x) in (bool, int, str)
def expired(*_):
    raise TimeoutError()
signal.signal(signal.SIGALRM, expired)
scope = {}
exec(compile(source, "<candidate>", "exec"), scope)
answers = []
for args in cases:
    hit = set()
    def trace(frame, event, arg):
        if event == "line" and frame.f_code.co_filename == "<candidate>":
            hit.add(frame.f_lineno)
        return trace
    if tracing:
        sys.settrace(trace)
    signal.setitimer(signal.ITIMER_REAL, .15)
    try:
        result = scope[name](*args)
        if adapter == 'generator':
            import types, itertools
            result = list(itertools.islice(result,257)) if isinstance(result,types.GeneratorType) else None
        elif adapter == 'tuple_pairs' and type(result) is list:
            result = [list(x) if type(x) is tuple and len(x)==2 else None for x in result]
        if structured:
            answers.append({'value':json.loads(json.dumps(result))} if supported(result) else {'error':'Unsupported result type'})
        else:
            answers.append(result if type(result) in (bool, int) and result.bit_length() < 64 else None)
    except Exception as exc:
        error = {'error':type(exc).__name__}
        if tracing:
            tb = exc.__traceback__
            frames = []
            while tb:
                if tb.tb_frame.f_code.co_filename == "<candidate>":
                    frames.append([tb.tb_frame.f_code.co_name, tb.tb_lineno])
                tb = tb.tb_next
            error.update(frames=frames[-3:], message=str(exc)[:120])
        answers.append(error if structured else type(exc).__name__)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        if tracing:
            sys.settrace(None)
            answers[-1] = {'observed':answers[-1], 'lines':sorted(hit)[:120]}
print(json.dumps(answers))
"""


def valid_cases(values, excluded, task=DEFAULT):
    if not isinstance(values, list):
        return []
    return list(dict.fromkeys(tuple(pair) for pair in values[:12]
                if task.valid(pair) and tuple(pair) not in excluded))


def execute(command, payload, name):
    # Bound both host pipes independently of behavior inside the container.
    proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    buffers = [bytearray(), bytearray()]
    overflow = threading.Event()

    def drain(pipe, buf):
        with pipe:
            while chunk := pipe.read(4096):
                if len(buf) + len(chunk) > 16384:
                    overflow.set()
                    proc.kill()
                    return
                buf.extend(chunk)

    readers = [threading.Thread(target=drain, args=(pipe, buf), daemon=True)
               for pipe, buf in zip((proc.stdout, proc.stderr), buffers)]
    for thread in readers:
        thread.start()
    def send():
        try:
            with proc.stdin:
                proc.stdin.write(payload)
        except (BrokenPipeError, OSError):
            pass
    writer = threading.Thread(target=send, daemon=True)
    writer.start()
    timed_out = False
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        timed_out = True
        proc.kill()
        proc.wait(timeout=5)
    for thread in [writer, *readers]:
        thread.join(timeout=5)
    if timed_out or overflow.is_set():
        subprocess.run(['docker', 'rm', '-f', name], capture_output=True, timeout=15)
        return None
    if proc.returncode in (125, 126, 127):
        raise RuntimeError(buffers[1][:500].decode(errors='replace') or 'Docker launch failed')
    if proc.returncode:
        # Docker Desktop can report a missing engine with exit 1, which Python
        # also uses for worker errors. Confirm daemon health before grading.
        health = subprocess.run(['docker', 'info', '--format', '{{.ServerVersion}}'],
                                capture_output=True, timeout=15)
        if health.returncode:
            raise RuntimeError('Docker engine unavailable: ' +
                               health.stderr[:500].decode(errors='replace'))
        return None
    return bytes(buffers[0])


def evaluate(source, cases, image, task=DEFAULT, *, trace=False):
    name = 'patchlab-' + uuid.uuid4().hex
    command = ['docker', 'run', '--rm', '-i', '--pull=never', '--name', name,
               '--network=none', '--read-only', '--user=65534:65534', '--cap-drop=ALL',
               '--security-opt=no-new-privileges', '--pids-limit=12', '--memory=64m',
               '--memory-swap=64m', '--cpus=0.5', '--ulimit', 'cpu=2:3', '--log-driver=none',
               image, 'python', '-IB', '-c', WORKER]
    structured = hasattr(task,'matches')
    output = execute(command, json.dumps([source, task.name, cases, structured, trace, getattr(task,"adapter",None)]).encode(), name)
    try:
        answers = json.loads(output or b'null')
        if not isinstance(answers, list) or len(answers) != len(cases):
            raise ValueError()
    except (ValueError, UnicodeError, RecursionError):
        answers = ['Invalid or incomplete worker output'] * len(cases)
    rows = []
    for args, answer in zip(cases, answers):
        coverage = []
        if trace and isinstance(answer,dict) and "observed" in answer:
            coverage = answer.get("lines", [])
            answer = answer["observed"]
        expected = task.oracle(*args)
        passed = type(answer) is type(expected) and answer == expected
        if structured:
            has_value = isinstance(answer,dict) and 'value' in answer
            actual = answer['value'] if has_value else answer
            passed = has_value and task.matches(args,actual,expected)
        else:
            actual = answer
        rows.append(dict(args=args, expected=expected, actual=actual, passed=passed))
        if trace:
            rows[-1]["lines"] = coverage
    return rows
