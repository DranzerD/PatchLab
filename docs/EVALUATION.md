# PatchLab evaluation

## Final semantic repair campaign

The previously examined 17 algorithms serve only as retrospective evidence or development material in this campaign. Six old tasks were used to compare one-line statement selection, occurrence-addressed one-line replacement and bounded three-line edits. The selected interface was frozen before inference on six fresh QuixBugs tasks and two real Humanize function-level defects. Four model arms ran at two seeds. Deterministic mutation search ran once per task. The model budget was 512 generated tokens per trial across all roles. Public and private inputs were disjoint.

Each model arm verified 2/16 trials. The previous single-shot repaired Hanoi, localized single-shot and iterative repaired k-heapsort, and full mode repaired Humanize's empty-list formatter. Mutation search uniquely repaired knapsack in 1/8 deterministic trials. A separate probe experiment detected one historical, publicly passing, incorrect quickselect patch with deterministic inputs and none with model-generated inputs. All nine accepted fresh artifacts replayed. No aggregate improvement in LLM semantic success was demonstrated.

[Final report and method-level metrics](FINAL_SEMANTIC_REPORT.md) | [Frozen protocol](../experiments/semantic/PROTOCOL.txt) | [Machine-readable comparison](../experiments/semantic/summary.json)

## Engineering sprint protocol

The sprint divides 20 pinned QuixBugs tasks by purpose. The original three are development tasks for interface selection. Seventeen different functions form the task-held-out evaluation. Each has its own argument-domain validator, public examples, seeded private cases and host oracle. No reference solutions were loaded. Thirty-two distinct private inputs per task are generated from seed 482031, except Pascal's triangle, whose bounded domain leaves nine after the three public inputs. Duplicate public inputs and private overlaps are filtered. These are finite functional checks.

The development comparison used the same two seeds, local model digest, visible baseline observations, one call and 512-token ceiling per observation. After three interfaces produced zero valid edits, a fourth was evaluated on development data. The decision and amendment are saved in the [protocol](../experiments/sprint/PROTOCOL.txt). The audit's 19/50 applied edits used different prompts, attempts and tasks. Interpret the development head-to-head separately from the audit-to-sprint descriptive comparison.

The primary matrix pairs four modes on all 17 tasks at seed 17. The first four tasks alphabetically were also evaluated at seed 29. Mode order rotates by task and repeat. All share the model, temperature zero, 4,096-token context, image digest, exact source, 512-token total generation budget and same split per task. Stage prompts and actual compute differ. The primary table uses one independent row per algorithm per mode. Repeats are reported separately. The uncertainty calculation resamples whole paired tasks with replacement 10,000 times using a fixed reporting seed. This describes sensitivity within the selected sample.

```powershell
.\.venv\Scripts\python -m patchlab.interfaces runs/interfaces
.\.venv\Scripts\python -m patchlab.interfaces runs/interfaces --statement-only
.\.venv\Scripts\python -m patchlab.sprint --output runs/new-sprint
.\.venv\Scripts\python scripts/sprint_metrics.py runs/new-sprint --output runs/new-summary.json
.\.venv\Scripts\python scripts/replay.py experiments/sprint/trials --output runs/sprint-replay.json
```

The runner requires the pinned qwen3:4b digest. Read times as observed end-to-end latency on this machine. Validity counts proposals passing the edit and compile checks. Duplicates remain in this denominator and are recorded separately. False acceptance is hidden failure among graded candidates. A generated-test catch requires a candidate to pass all existing development cases and then fail at least one new probe. Regression preservation uses executed edits on tasks with an originally passing example.

[Expanded results and task-level limitations](IMPROVEMENT_REPORT.md)

### Measured primary comparison

| Workflow | Valid proposals | Verified tasks | Mean seconds |
|---|---:|---:|---:|
| Single-shot | 13/17 | 3/17 | 2.87 |
| Iterative feedback | 23/35 | 4/17 | 4.74 |
| Without generated tests | 24/37 | 3/17 | 8.98 |
| Full | 24/37 | 3/17 | 9.30 |

The matched held-out single-shot controls yielded 5/17 valid edits with the legacy interface and 2/16 with whole-function replacement. One whole-function request returned no proposal. Category outcomes, uncertainty, practical runtimes and recorded limitations appear in the [sprint report](IMPROVEMENT_REPORT.md).

The exploratory native-argument tester admitted three inputs and changed zero of 17 verdicts. Its three verified patches were regraded separately. [Follow-up metrics](../experiments/sprint/followups.json)

The controls and the exploratory native-argument tester can be rerun separately. These are post-selection experiments.

```powershell
.\.venv\Scripts\python scripts/interface_controls.py runs/interface-controls
.\.venv\Scripts\python -m patchlab.sprint --mode full --typed-tests --output runs/typed-tests
.\.venv\Scripts\python scripts/check_oracles.py
```

## Historical audit protocol and results

The upstream fixture revision is 4257f44b0ff1181dedaedee6a447e133219fcebf. Only original buggy modules and their license are vendored. The audit uses PatchLab-authored public and final tests. No upstream corrected module is used. [Pinned QuixBugs source](https://github.com/jkoppel/QuixBugs/tree/4257f44b0ff1181dedaedee6a447e133219fcebf)

| Task | Defect category | Public examples | Independent grading oracle |
|---|---|---:|---|
| gcd | Recursive arguments | 4 | Standard-library math.gcd |
| bitcount | Bitwise update | 4 | Integer bit_count |
| is_valid_parenthesization | Termination condition | 4 | Repeated removal of adjacent matched parentheses |

The sample was selected for scalar outputs, distinct defect mechanisms and inexpensive oracles. The registered integer input domain is nonnegative and bounded for generated tests. Parentheses inputs are strings of at most 64 parentheses. Each task has 48 unique final argument lists disjoint from the public cases. The parentheses generator includes balanced strings and unconstrained strings. Oracle answers are computed on the host. Generated tests that overlap final inputs are discarded. The SHA-256 digest of each frozen split is in every trace.

## Experiment conditions

The audit is a fresh protocol. Compared with the historical gcd pilot it uses explicit task contracts, a distinct fixed split seed, per-case timers, a reviewer only on actionable retries and task-specific structured schemas. Historical results remain in their original directories and never enter the audit comparison. The audit protocol was implemented before the matrix started and was left fixed across its execution.

All four modes use the same source, public cases and independent final cases per task. The split seed is 20261123. Inference seeds are 17 and 29 with temperature zero, 4,096 context tokens, local qwen3:4b and a shared 2,048 output-token limit. Runs are sequential with rotated mode order. This balances some order effects. Single-shot can spend its entire allowance in one call. Other modes cap each repair at 1,024 tokens, investigation and review at 200, and test synthesis at 300. Input tokens, call counts and runtime are measured separately. Wall time includes orchestration, model loading when needed and container startup.

Use the setup in the README, then run the following from the project root. Choose an empty output directory.

```powershell
.\.venv\Scripts\python -m patchlab.benchmark --output runs/reproduction
.\.venv\Scripts\python scripts/analyze.py runs/reproduction --output runs/summary.json
.\.venv\Scripts\python scripts/analyze.py experiments/audit/trials
```

The analyzer requires a complete paired matrix and matching model digest, code hash, image, budget, split and task-source hashes. It exports mode metrics, per-task counts, seed-level counts, role costs and paired wins/ties/losses. Each run contains model responses, public evidence, emitted diffs, generation attempts and final grades when reached. An unsuccessful run is part of the denominator. Infrastructure failures are counted separately. Seeds support comparison across repeated runs, with no guarantee of byte-identical model outputs.

## Metric definitions

- Verified repair rate divides final-grade successes by completed reproduced trials.
- Regression-free rate divides candidates preserving all originally passing public cases by all executed candidates with an originally passing example. Malformed proposals never reach execution.
- False acceptance divides hidden failures by development-passing candidates sent for grading. A zero denominator yields null.
- Mean attempts counts completed repair calls, including malformed proposals. Mean and median time use all completed reproduced trials. Successful-only mean time is also in JSON.
- Input and generated tokens come from Ollama. Per-role call durations and end-to-end wall times are distinct. There were no paid inference calls. Electricity, hardware cost and joules were unmeasured.
- A unique tester catch occurs when an attempt passes all original public cases and fails a generated case. Counts of failed generated cases include reused probes on later attempts.

## Observed results

| Mode | Verified | Regression-free executed candidates | Hidden failures / graded | Mean attempts | Mean / median seconds | Input / output tokens across six runs |
|---|---:|---:|---:|---:|---:|---:|
| Single-shot | 2/6 | 4/4 | 0/2 | 1.00 | 7.22 / 5.09 | 1,542 / 556 |
| Iterative feedback | 2/6 | 6/6 | 0/2 | 2.33 | 8.97 / 8.89 | 3,516 / 1,091 |
| Full workflow | 1/6 | 4/5 | 0/1 | 2.67 | 21.29 / 17.14 | 8,507 / 2,773 |
| Without test generation | 2/6 | 2/4 | 0/2 | 2.33 | 13.93 / 14.55 | 5,795 / 1,863 |

| Category and task | Single | Feedback | Full | Without test generation |
|---|---:|---:|---:|---:|
| Recursive arguments, gcd | 2/2 | 2/2 | 1/2 | 2/2 |
| Bitwise update, bitcount | 0/2 | 0/2 | 0/2 | 0/2 |
| Termination condition, parentheses | 0/2 | 0/2 | 0/2 | 0/2 |

All 24 trials reproduced their original failure. Every development-passing candidate passed the final grade. All seven verified artifacts repaired gcd. Applying the standalone diffs with Git and rerunning the private batch produced 48/48 passes for each artifact. These replays use the same split and do not enlarge the evaluation set. [Run records](../experiments/audit/trials) · [Machine-readable metrics](../experiments/audit/summary.json) · [Replay outcomes](../experiments/audit/replay.json)

## What the agents contributed

- **Investigation.** At seed 17 the full gcd trace blamed the base case even though that example had passed. Its three proposals were invalid before the tester ran. On bitcount, one assessment treated the timeout as an environment issue and missed the bitwise update. The design did not separately ablate the investigator, so its marginal localization benefit remains unknown.
- **Test generation.** Five calls took 23.70 seconds and generated 30 newly accepted inputs across trials. There were 38 failed generated-case executions counting reruns. Zero attempts passed all public examples and failed only a generated case. The mechanism did detect a deliberately overfit patch in the scripted integration test.
- **Review.** Two full-workflow reviews took 5.75 seconds in total. One correctly identified an equivalent loop-guard rewrite. Later repairs repeated the rewrite. The reviewer never authorizes acceptance. Its independent benefit is unmeasured.
- **Iteration.** Feedback spent 1,091 output tokens versus 556 for single-shot and produced the same two verified outcomes. Both successful feedback runs repaired gcd on the first attempt.
- **Cost and paired comparisons.** Relative to single-shot the full workflow used 4.99 times the output tokens and 2.95 times the mean wall time. Against each comparator it won zero pairs, tied five and lost one. The loss occurred before any tester call in that full run. The observed difference cannot be attributed to the tester producing a harmful case.

At seed 17, single/feedback/full/ablation achieved 1/3, 1/3, 0/3 and 1/3. At seed 29 all four achieved 1/3. These repeated measurements share three tasks and one split per task. Treating 24 rows as independent defects would understate uncertainty. Task selection, model familiarity with public algorithms, a cold first model call, local machine load, nondeterministic responses, the small sample and the one-line edit restriction all limit generalization. The final traces are now public evaluation artifacts. Future development should reserve fresh tasks and splits before changing prompts.

## Failure analysis

Across modes, only 19 of 50 repair proposals yielded an executable edit. The parser rejected 17 of 20 parentheses proposals, 11 of 20 bitcount proposals and 3 of 10 gcd proposals. The three applicable parentheses edits still failed development. On bitcount some models changed the guard from while n to while n != 0, leaving the faulty update untouched. These records motivate a separately evaluated edit interface with line selection and better retry context. Do not pool a future interface with this protocol.

To replay accepted patches independently, run the following after installing Git and starting Docker. Git applies the saved diff to a temporary copy of the fixture. Each replay uses the pinned digest and rechecks the original source and split fingerprints.

```powershell
.\.venv\Scripts\python scripts/replay.py experiments/audit/trials --output runs/replay.json
```
