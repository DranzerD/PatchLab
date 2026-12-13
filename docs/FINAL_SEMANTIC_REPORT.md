# Final semantic repair assessment

**Present PatchLab as an autonomous program-repair evaluation framework.** Its strongest result is that it can distinguish a well-formed edit, a repair that passes public examples, and a repair that survives independent grading. On eight fresh defects, the previous single-shot, localized single-shot, iterative, and multi-agent workflows each verified two of 16 trials. They solved different defects. Generic mutation search solved an additional defect without inference. None of these outcomes establishes a general multi-agent accuracy advantage.

## Where valid repairs failed

The [failure ledger](../experiments/semantic/failure-ledger.json) maps each unsuccessful proposal from the preceding sprint to its raw trace, attempt, diff or validation error, and a failing case when available. It includes development interface comparisons, the 84-run matrix, typed-tester follow-up, and held-out interface controls.

| Retrospective primary classification | Observations | Example |
|---|---:|---|
| Wrong statement selection | 99 | Changing the merge tail cannot terminate recursion on a singleton. Three next-permutation edits made an extra copy after the faulty successor comparison. |
| Incorrect replacement logic at a relevant site | 27 | Replacing tuple-key lookup with nested indexing broke a dynamic-programming update. Returning the rank from quickselect yielded an index instead of the requested element. |
| Validation or output format | 101 | No-op edits, invalid syntax, location mismatches and oversized replacements never became executable semantic repairs. |
| Infrastructure | 1 | Ollama returned no whole-function proposal for one scheduled control. |

The 126 semantic failures represent 23 distinct task/diff combinations. Forty-eight attempts repeated a previously rejected executable candidate. Twenty-four involved identifiable redundant operations, such as reversing an equality comparison or recopying a list. These labels describe code behavior. Private model reasoning cannot be recovered from a diff.

The ledger flags 39 wrong-site attempts in three tasks whose historical feedback lacked a candidate source frame, and 29 wrong-site attempts involving an ambiguous statement or missing boundary handling. These flags overlap. They establish missing evidence or a representational obstacle, but cannot prove that additional context would have fixed the proposal. Two statement-protocol responses explicitly supplied multiple lines. No historical failure demonstrated that a multi-line edit was necessary. One genuine quickselect proposal passed every original public case and failed independent grading; it became a test of whether extra probes can detect a real incorrect repair.

## What changed

- Public executions can record a bounded set of visited source lines, exception class, short message, and the final three candidate stack frames. The host ranks executed lines using failing and passing case coverage (Ochiai). Repair sees numbered executable context, original observations and prior edit feedback. A coverage score is a localization hint; timeouts and adjacent statements on the same path can produce ties.
- Added an occurrence-addressed editor for one physical line or a bounded replacement of up to three lines. The host restricts locations to function-body statements, preserves inherited indentation, compiles, checks the surrounding module AST, rejects unchanged function syntax and emits an auditable diff. Every execution still goes through the resource-limited Docker verifier.
- Added a model-free control that ranks local comparison, arithmetic, logical and numeric boundary mutations using public execution coverage. It attempts up to 16 unique compiling candidates, checks available independently generated probes, and grades the first survivor once. A zero-attempt result is possible when no supported mutation applies. Search has a different execution budget from the LLM arms.
- Retained the existing specialist roles. No UI changes or additional agents were used. An independent-check outage also uncovered a Docker exit-code ambiguity. The verifier now checks daemon health before counting a nonzero worker exit as a failed candidate.

## One line versus a bounded block

The six development tasks came from the previously examined benchmark. Each of three interfaces received the same execution evidence, model, 512-token ceiling and two seeds. The original 17-task set is retired from claims about generalization. [Development traces](../experiments/semantic/development)

| Development interface | Valid proposals | Verified repairs |
|---|---:|---:|
| Unique source statement with inherited indentation | 12/12 | 2/12 |
| Numbered occurrence, one replacement line | 1/12 | 0/12 |
| Numbered occurrence, up to three replacement lines | 0/12 | 0/12 |

Both statement successes repaired the longest common substring task. All 12 block responses supplied leading indentation that the schema directed the host to supply. The registered selection rule chose the statement interface before fresh-task evaluation. A follow-up stripped only common redundant indentation from the already-recorded responses and reapplied the same scope and compile checks. This produced 4/12 valid one-line edits and 10/12 valid block edits. Neither group verified a single repair. Formatting masked a semantic failure: accepting more lines of valid Python still did not repair these bugs. [Sensitivity results](../experiments/semantic/indent-sensitivity.json) This experiment tests the particular representations available to this model. It cannot establish that larger repairs are intrinsically less effective.

## Fresh-task evaluation

Six previously unevaluated QuixBugs algorithms and two historical Humanize defects replaced the old held-out tasks. Repair code was developed on six old tasks. Four new algorithm sources and the two library extracts were inspected for fixture setup; kheapsort and Hanoi were retrieved after repair-tool freeze. No fresh-task hidden failures or upstream corrected implementations were supplied to the model. Humanize selection used public release descriptions of the regressions. The sample is curated, and the model may have seen these projects during training.

The four model arms shared qwen3:4b at the recorded digest, temperature zero, 4,096-token context, a 512-generated-token ceiling per trial, seeds 13 and 31, the same public cases and 24 private cases per task. Single-shot had one proposal. Iterative and specialist workflows had up to three. The previous single-shot arm used the earlier prompt and evidence, so its comparison with localized single-shot measures the entire context change. Different prompts and actual token counts prevent a causal claim about coverage alone. [Trial records](../experiments/semantic/final) | [Metrics](../experiments/semantic/summary.json) | [Protocol and task split](../experiments/semantic/PROTOCOL.txt)

| Workflow | Valid / proposed | Verified / trials | Mean / median seconds | Total input / output tokens |
|---|---:|---:|---:|---:|
| Previous single-shot | 14/16 | 2/16 | 3.03 / 3.13 | 5,404 / 709 |
| Localized single-shot | 12/16 | 2/16 | 3.18 / 3.20 | 6,174 / 744 |
| Localized iterative | 20/36 | 2/16 | 5.63 / 5.45 | 16,242 / 1,734 |
| Localized multi-agent | 19/37 | 2/16 | 10.55 / 10.17 | 28,534 / 3,471 |
| Deterministic mutation search | 79/79 emitted candidates | 1/8 | 4.87 / 5.38 | 0 / 0 |

The model-free row counts unique compiling candidates emitted by the search. Its validity rate is guaranteed by construction and cannot be compared directly with model proposal validity. Each model arm's two successes occurred on the same task at both seeds and on its first proposal. No retry rescued a failed proposal. Full mode took 3.32 times the mean time of localized single-shot. It repaired an empty-list formatting bug that single-shot missed, while missing the generator repair single-shot achieved. At the distinct-task level that is one win, one loss and six ties. Repeated seeds do not create 16 independent defects.

| Task | Verified outcome |
|---|---|
| Hanoi | Previous single-shot moved the disk to the destination peg. |
| k-heapsort | Localized single-shot and iterative repair skipped the input prefix already in the heap. |
| Knapsack | Deterministic search changed a strict capacity comparison to an inclusive one on its fourth candidate. All model arms missed this repair. |
| Humanize natural_list | Full mode guarded the final index lookup for an empty list. |
| Next palindrome, subsequences, text wrapping, Humanize fractional | No evaluated arm verified a repair. |

There were zero hidden failures among nine graded fresh candidates. This is conditional on reaching the grader. Counting the union of successful methods gives four distinct defects; no single method achieved four. Choosing the best arm after seeing a grade would leak evaluation information.

## Did generated tests catch a real incorrect repair?

Yes for deterministic probes in a separate replay. The fresh multi-agent arm admitted zero generated inputs and changed no grading decisions. Its comparison supplies no evidence for the usefulness of model-generated tests.

To test the mechanism on actual model output, we collected **all six distinct historical task/diff pairs** on the preceding 17-task suite that had passed development execution, including the interface controls. Git applied each patch before probing. The generators received no held-out results. An independent seeded generator supplied four disjoint valid inputs per patch. The model tester had up to four proposals per patch and yielded three admissible inputs in total.

One quickselect patch passed all three original examples and failed five of 32 historical held-out cases. On array `[-3, -2]` with zero-based rank `1`, a deterministic probe obtained `-3` instead of `-2`. That would reject the incorrect patch before private grading. The model tester produced no admissible input for this candidate. Neither generator rejected any of the five candidates that also passed their private grades. The measured incremental yield is **one real candidate caught by 24 deterministic probes, zero by the three admitted model probes**. This was a retrospective screening experiment with one independently graded negative. It was not an increase in the fresh repair rate. [Probe outcomes and calls](../experiments/semantic/probe-study.json)

## Verification and limitations

All nine accepted fresh patch files reapplied with Git and passed 24/24 private cases in fresh containers. The original buggy programs failed between 2 and 24 private cases on seven tasks. The eighth, natural_list, passed 24/24 private inputs even before repair; its public empty-list regression is essential evidence. Thus the label verified always includes the public gate and a finite independent regression suite. [Patch replays](../experiments/semantic/replay.json) | [Original-program private grades](../experiments/semantic/originals-private.json)

The full Docker-enabled suite passed 97 tests. During ancillary checks the Docker engine was offline, and a previously unhandled CLI exit code made healthy patches appear to fail. Those interrupted records were preserved and excluded. The four affected checks were rerun after restoring the engine and adding an infrastructure regression test. The 36 development and 72 fresh-task traces contain none of the invalid-worker-output diagnostics from this outage. [Test output](../experiments/semantic/tests.txt) | [Interrupted checks](../experiments/semantic/interrupted-checks)

**Positioning.** The framework claim rests on reproducible experiments, distinct model-free and LLM controls, and the ability to expose both algorithmic defects and grader weaknesses. The previous interface-validity improvement remains a sound secondary result. The fresh experiment provides no aggregate semantic uplift from localization, retries, multi-line generation or extra roles. Two seeds on eight deliberately selected tasks provide little basis for ranking methods beyond this run. The small local model, finite domains and serial inference limit generalization.

## Real-world scope

Two unmodified function bodies came from Humanize 4.15.0. The target bugs were formatting an empty list and printing two minus signs in a negative mixed number. Both reproduced in the pinned Linux Python image. The English string-list and finite numeric-string domains require only the standard library. The grader independently formats expected lists and computes fractional expectations using rational arithmetic. These are function-level regressions; package integration, locale behavior and nonfinite inputs were outside evaluation. The empty-list bug has a unique triggering argument already visible in the public suite, so disjoint hidden examples mainly check preservation of other behavior. [Source revision and licenses](../experiments/semantic/README.md)

## Reproduction

Use the Windows Python environment and Docker image setup in the [README](../README.md). Run from the repository root with Docker Desktop and local Ollama active. Choose empty directories for new campaigns. The probe and sensitivity scripts read the preserved campaign paths; their default saved outputs are described in the artifact inventory.

```powershell
.\.venv\Scripts\python scripts/semantic_failures.py
.\.venv\Scripts\python -m patchlab.semantic.run development runs/semantic-dev
.\.venv\Scripts\python -m patchlab.semantic.run final runs/semantic-final --development runs/semantic-dev
.\.venv\Scripts\python scripts/semantic_metrics.py experiments/semantic --output runs/semantic-summary.json
.\.venv\Scripts\python scripts/semantic_probe_study.py runs/probe-study.json
.\.venv\Scripts\python scripts/semantic_indent.py
.\.venv\Scripts\python scripts/semantic_grade_check.py
.\.venv\Scripts\python scripts/replay.py experiments/semantic/final --output runs/semantic-replay.json
$env:PATCHLAB_DOCKER_TESTS = '1'
.\.venv\Scripts\python -m pytest -q
```

## Three resume bullets

- Built a local Python program-repair evaluation framework with sandboxed execution, coverage-based fault localization, bounded edits, and independent grading; evaluated four LLM workflows and a deterministic search control across eight fresh defects.
- Classified 227 unsuccessful repair proposals, tracing 126 semantic failures to 23 distinct task/diff combinations and distinguishing wrong edit locations from incorrect replacement logic.
- Ran 36 development and 72 fresh-task trials, reproducing two historical Humanize regressions and verifying complementary repairs from a specialist workflow and zero-token mutation search.
