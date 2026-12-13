# PatchLab resume-readiness audit

## Current assessment after the improvement sprint

**7.5/10 for applied AI engineering.** On 17 task-held-out algorithms, statement selection yielded 13/17 valid single-shot proposals and three verified repairs. The matched legacy interface yielded 5/17 valid proposals and one verified repair. Iterative repair verified 4/17 tasks; full and tester-disabled modes each verified 3/17. All primary successes occurred on first attempts. The measurements support the edit-interface change. They do not establish a benefit from additional model roles.

The 84-run matrix includes 16 preselected repeat observations. Thirteen accepted patch artifacts replayed on their frozen Docker grades. The historical score and results below remain specific to the earlier three-task audit. [Improvement report, scoring and updated resume bullets](IMPROVEMENT_REPORT.md)

## Historical audit

## Executive assessment

**7/10. Include PatchLab on an applied AI or software engineering resume as a measured program-repair experiment.** A candidate can demonstrate a real executable patch, explain why passing public tests is insufficient, replay the grade without inference and defend the choice of a simpler baseline. A claim that specialist agents improved repair accuracy would contradict the audit.

Three pinned QuixBugs algorithms were evaluated with two inference seeds and four configurations. The single-shot baseline verified 2/6 trials; the full workflow verified 1/6. Every verified artifact repaired gcd. None of the systems repaired bitcount or is_valid_parenthesization during this campaign. The experimental unit is a task/seed pair, and the evidence covers only three distinct defects.

## Feature verification matrix

| Capability | Status | Evidence and scope |
|---|---|---|
| Load a buggy Python program | Implemented and tested for registered tasks | All 24 trials loaded pinned source and reproduced a public failure. Unknown task names fail CLI parsing. General repository ingestion is unimplemented. |
| Interpret failure evidence | Implemented and exercised, quality partial | Six full-workflow investigator calls. Some blamed passing base cases or the environment. Localization accuracy has no independent score. |
| Propose and apply a minimal fix | Implemented and tested | 50 proposals, 19 applicable edits. Remaining proposals failed exact-match or one-line constraints. Successful diffs were independently applied with Git. |
| Test a candidate in isolation | Implemented and tested locally | Docker integration tests inspected non-root UID, read-only root, loopback-only network and absence of the Docker socket. CPU-bound loops and excessive output failed closed in tested cases. |
| Generate counterexamples | Implemented and tested | 30 additional model-proposed inputs admitted. No incremental rejection in the benchmark. A Docker test using a scripted proposer demonstrated rejection of a publicly passing overfit candidate. |
| Detect regression and retry | Implemented and tested | Scripted Docker test intentionally broke the originally passing gcd base case and recovered on the next edit. Live trials include regressions and exhausted attempt counts. |
| Review a patch | Implemented and exercised, advisory only | Two full-workflow review calls. One identified a redundant condition. Acceptance authority belongs to the grader. |
| Grade independently | Implemented and tested | Three host oracles, 48 private inputs per task. Deliberately overfit fixture failed hidden grading without retry. Seven saved verified diffs were independently replayed. |
| Handle model, budget and schema failures | Implemented with limits | Unavailable model and a one-token budget produced separate CLI records. Tests cover malformed JSON, an injected transport failure and invalid edits. Transient service recovery and mid-trial resumption are unimplemented. |
| Record evidence and compare modes | Implemented and tested | Matrix analyzer checked 24 records for complete pairs and consistent configuration. Streamlit rendered 24 rows. Role responses, diffs, grade rows and per-call usage are inspectable. |
| Autonomous tool selection, multi-file repair, production deployment | Unimplemented | The host selects all tools. Each edit targets one line in one function. No production service or repository-scale benchmark was evaluated. |

## Architecture and engineering review

Four named roles share one local model. LangGraph routes a serial workflow around deterministic tools. No role invokes a tool directly. A full-mode trace can contain fewer than four roles when an edit is malformed or when the first candidate passes. An honest interview description is a role-specialized, execution-guided repair workflow. The meaningful baseline difference is which information and model calls are available before verification. [Component interfaces and graph lifecycle](ARCHITECTURE.md)

The verifier and edit parser can be tested without inference. The graph keeps candidate text in memory, applies each edit against the original source and exposes a diff for replay. The host computes expected outputs. The principal maintainability issue is mutable untyped graph state distributed across a dict and closures. The task registry currently supports small integer or Boolean results. Extending to repository builds or richer outputs would require a different worker protocol.

The original implementation hardcoded gcd in the worker, diff filenames, test schema and prompts. A batch-level failure could mask passing cases. Boolean outputs could not be graded. The worker shell truncated stdout inside the container, and malformed output or container failure had limited diagnostic detail. An optional review could consume the remaining tokens after the candidate had passed. The initial model lookup could report an unhelpful StopIteration. The legacy summary grouped some unlike settings together and lacked matrix and split checks.

## Improvements and verification

- Introduced three explicit task contracts with bounded inputs, typed output checks and independent oracles. Task selection reaches prompts, structured test inputs, fixture selection, worker entry points and emitted diff paths.
- Added per-case timers for ordinary nonterminating functions, independent host-side bounds on stdout and stderr, and worker failure handling. Docker remains a dependency and a shared-interpreter worker remains susceptible to interference from candidate code.
- Moved advisory review to failed, executable candidates with an available retry. Recorded per-call limits and seconds. A denied repair call no longer increments the attempt count. Missing models produce a readable diagnosis.
- Separated split generation from inference seeds, fingerprinted splits, rotated mode order and implemented a complete paired-matrix analyzer. Recorded actual data before calculating any averages. No prior pilot results were pooled or discarded.
- Added deterministic Docker integration tests, a clean-environment dependency lock, a Git-based patch replay tool and a dashboard that can coexist with summary JSON files. Replaced stale pilot-only documentation.
- Preserved the one-line acceptance rule throughout the audit benchmark. The engineering changes and new split define a new protocol, documented before interpreting results. There was no post-grade prompt tuning or relaxation of failed assertions.

## Tests and reproducibility evidence

| Check | Result |
|---|---|
| Original suite before changes | 11 passed |
| Updated suite with live Docker enabled | 28 passed, including 9 Docker integration cases |
| Clean Windows virtual environment | Pinned dependency installation and pip check succeeded. 19 fast tests passed, 9 opt-in Docker tests skipped in that invocation. |
| End-to-end campaign | 24/24 completed, zero infrastructure errors |
| Replay via Git and a fresh container | 7/7 verified patch artifacts again passed 48/48 final inputs each |
| User-facing failure paths | Missing local model gave infrastructure_error. A one-token budget gave budget_exhausted with zero repair attempts. Unknown tasks were rejected by the CLI. |
| Dashboard | Streamlit AppTest rendered the 24-row audit matrix |

The synthetic tests supply known model responses so they can isolate routing and grading behavior. The benchmark instead calls local Ollama. Recorded replay re-executes checked-in model-produced diffs without requesting another model response. [Test output](../experiments/audit/tests.txt) | [Edge-case records](../experiments/audit/edge) | [Replay results](../experiments/audit/replay.json)

## Benchmark results and ablations

| Mode | Verified | Regression-free executed edits | False acceptances | Mean attempts | Mean / median seconds | Input / output tokens |
|---|---:|---:|---:|---:|---:|---:|
| Single-shot | 2/6 | 4/4 | 0/2 | 1.00 | 7.22 / 5.09 | 1,542 / 556 |
| Iterative feedback | 2/6 | 6/6 | 0/2 | 2.33 | 8.97 / 8.89 | 3,516 / 1,091 |
| Full workflow | 1/6 | 4/5 | 0/1 | 2.67 | 21.29 / 17.14 | 8,507 / 2,773 |
| Without test generation | 2/6 | 2/4 | 0/2 | 2.33 | 13.93 / 14.55 | 5,795 / 1,863 |

Across six paired task/seed combinations the full workflow lost one and tied five against each comparator. Its only loss versus single-shot occurred on gcd at seed 17, where its proposals failed patch validation before test generation. Disabling the tester improved the observed count by one, but these traces do not establish that test generation caused the loss. Outcomes varied even where the modes had the same prefix before generation. There was no retry-only recovery in the feedback baseline. The mean runtime of full was 2.95 times single-shot; generated-token use was 4.99 times as high. The recorded inference cost is local time and token usage. No energy or financial estimate was made.

The seed-level full workflow scores were 0/3 and 1/3. One task represents each defect category. Conditional false acceptance was zero among seven graded candidates, all for one task. Those denominators cannot support a general accuracy, false-acceptance or localization claim. [Full methodology, category results, role analysis and threats to validity](EVALUATION.md)

## Recruiter assessment and remaining work

The project demonstrates applied AI engineering through explicit role interfaces, bounded inference, executable acceptance criteria, a falsifiable ablation, and replayable artifacts. Those are the strongest differentiators from a prompting tutorial. It offers stronger evidence for applied AI infrastructure and software engineering than for model training, autonomous planning or research-level repair accuracy.

The three largest weaknesses and the priorities they imply are:

1. **High, external validity.** Only gcd was repaired and it had already been used for development. Add unseen functions, independent tests and more defect types under a frozen protocol before claiming generalization. Keep significance claims out of the present resume.
2. **High, edit reliability.** 31/50 proposals failed before execution. On bitcount, even applicable edits repeated a semantically equivalent loop guard. Test a line-indexed replacement interface and preserve original failure evidence alongside format errors. Evaluate on fresh tasks after the change.
3. **High for an agent-performance claim, marginal role value.** More serial calls increased cost. Thirty generated probes added no decision-changing coverage here. Compare with deterministic probes and separately ablate investigation and review before attributing improvements to a role.

**Deployment priority.** Before accepting arbitrary or hostile uploads, review the container threat model, isolate candidate and worker more strongly, test infrastructure teardown failures, validate restart behavior and add operational resource accounting. **Maintenance priority.** Define typed state, persist interrupted runs and package more specific failure reasons. These items remain outside the demonstrated local algorithm benchmark.

For a resume today, lead with the evaluation and verifier. For an interview, be prepared to show a failed trace, reproduce a verified patch and describe the weak statistical support. A claim about improved multi-agent accuracy requires new evidence.

## Reproduction

Follow the [README quick start](../README.md) for installation and model/image setup. Use the pinned environment for the audit configuration. Run from the repository root in PowerShell.

```powershell
$env:PATCHLAB_DOCKER_TESTS = '1'
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m patchlab.benchmark --output runs/fresh-matrix
.\.venv\Scripts\python scripts/analyze.py runs/fresh-matrix --output runs/fresh-summary.json
.\.venv\Scripts\python scripts/replay.py experiments/audit/trials --output runs/replay.json
```

[Environment](../experiments/audit/ENVIRONMENT.md) | [Raw trials](../experiments/audit/trials) | [Summary](../experiments/audit/summary.json) | [20 interview questions](INTERVIEW_GUIDE.md)

## Three resume bullets

- Built a local Python program-repair workflow with LangGraph, Ollama and Docker that generates one-line diffs and verifies candidates against independent oracles.
- Benchmarked four repair configurations across three QuixBugs algorithms and two seeds in 24 paired trials, measuring repair success, regression preservation, latency and token usage.
- Implemented and tested resource-limited execution and held-out grading, independently replaying seven accepted patch artifacts against 48 cases each and exposing 31 invalid proposals across 50 attempts.

## Readiness score

| Criterion | Available | Earned | Reason |
|---|---:|---:|---|
| Executable engineering | 2 | 1.75 | Real inference, isolated verification and replay; narrow edit and task interfaces |
| Experimental design | 2 | 1.50 | Paired baselines, fixed splits and ablation; one model, three defects |
| Validation and reproducibility | 2 | 1.75 | Clean dependency installation, raw records, edge tests and replay; exact inference repeatability remains open |
| Demonstrated repair value | 2 | 0.50 | One distinct algorithm repaired with no measured advantage from added roles |
| Interview defensibility | 2 | 1.50 | Traceable claims and failure analysis; production readiness and independent role effects remain open |
| **Total** | **10** | **7.00** | **Strong engineering project with defensible, narrowly scoped results** |
