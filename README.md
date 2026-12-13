# PatchLab

PatchLab is an **autonomous program-repair evaluation framework**. Its latest campaign compares local LLM repair with model-free mutation search using sandboxed execution, public failure evidence and a frozen independent grade.

On eight fresh defects, including two historical Humanize regressions, each of four LLM configurations verified 2/16 trials. They repaired different tasks. Deterministic search repaired knapsack without inference. In a separate replay, deterministic probes caught a real quickselect patch that passed its original public tests; the model-generated probes missed it. All nine accepted fresh artifacts passed independent Git-and-Docker replay. [Final semantic report, reproduction commands and resume bullets](docs/FINAL_SEMANTIC_REPORT.md) | [Raw evidence](experiments/semantic/README.md)

## Earlier engineering sprint

PatchLab tests whether additional language-model roles help repair buggy Python functions. A plausible patch can pass a visible example and still break other inputs. This project records the edit, runs it in a resource-limited container and grades it against an independent oracle before saving a verified patch.

## Measured result

The engineering sprint used 20 pinned QuixBugs algorithms, three for development and 17 for held-out evaluation. In the 17-task single-shot comparison, the original exact-text interface produced 5 valid proposals and 1 verified repair. A structured statement selector produced 13 valid proposals and 3 verified repairs under the same one-line restriction. Whole-function replacement produced 2 valid proposals from 16 returned responses and zero verified repairs. One local model request failed.

Across the four workflows, iterative feedback verified 4/17 tasks, single-shot verified 3/17, and both specialist configurations verified 3/17. Full mode averaged 9.30 seconds per task versus 2.87 for single-shot. The 84-trial matrix includes a four-task repeat. A separate typed-tester follow-up generated three admissible inputs and changed zero verdicts. [Improvement report](docs/IMPROVEMENT_REPORT.md) | [Raw trials](experiments/sprint/trials) | [Original audit](docs/RESUME_READINESS_AUDIT.md)

## How it works

LangGraph routes role-specific requests to one local model. The host supplies public evidence, applies a proposed one-line edit, checks syntax, runs tests in a resource-limited Docker container and grades once on private inputs. Investigation and review supply advice. Generated probes must satisfy the task contract. The model cannot read files or issue commands. Successful runs emit a JSON trace and a unified diff.

## Quick start on Windows

The audit used 64-bit CPython 3.11.9, Git, Docker Desktop in Linux container mode and Ollama. Start both services first. Run these commands from the repository root. The audit dependency file pins the Windows Python environment. The shorter requirements.txt supplies version ranges for other installations.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-audit.txt
ollama pull qwen3:4b
docker pull python@sha256:7fbad8e4652eae0186429a6f26cf5b23e27e8c6fd7ac4d0cfd7a6988cdeea1e1
.\.venv\Scripts\python -m patchlab.sprint --task sieve --mode single --seed 17 --output runs/demo
.\.venv\Scripts\python -m streamlit run dashboard.py
```

Select a sprint task from the CLI help. An omitted task runs the campaign. Use a fresh output directory. The legacy three-task driver remains available with python -m patchlab, including its CPU option. The sprint campaign uses the pinned model digest and Ollama's default hardware selection.

```powershell
.\.venv\Scripts\python -m patchlab.sprint --help
.\.venv\Scripts\python -m patchlab.sprint --output runs/fresh-matrix
.\.venv\Scripts\python scripts/sprint_metrics.py experiments/sprint/trials
.\.venv\Scripts\python scripts/replay.py experiments/sprint/trials --output runs/replay.json
$env:PATCHLAB_DOCKER_TESTS = '1'
.\.venv\Scripts\python -m pytest -q
```

The Streamlit dashboard exposes the sprint, tester follow-up and historical audit separately. The primary raw traces, selection protocol, archived runner, independent oracle checks and replay results are in the [artifact inventory](experiments/sprint/README.md).

## Scope and next work

Verification covers finite input suites and one changed line in a registered function. Each new task needs an independently authored oracle. The sandbox shares a kernel through Docker and the worker shares a Python interpreter with the candidate. No hostile multitenant deployment has been validated. The next research priorities are disambiguating repeated source statements and comparing model-generated probes with inexpensive deterministic probes on fresh tasks.

[Architecture](docs/ARCHITECTURE.md) | [Benchmark protocol and results](docs/EVALUATION.md) | [Interview guide](docs/INTERVIEW_GUIDE.md) | [Resume-readiness audit](docs/RESUME_READINESS_AUDIT.md)

The buggy fixtures come from the [pinned QuixBugs revision](https://github.com/jkoppel/QuixBugs/tree/4257f44b0ff1181dedaedee6a447e133219fcebf). Their MIT license is included in fixtures/LICENSE.
