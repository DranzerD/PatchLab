# PatchLab engineering improvement report

## Decision

Use statement selection for one-line repairs and treat single-shot and iterative feedback as the practical baselines. In the primary evaluation, iterative feedback verified four of 17 held-out algorithms. Single-shot and each specialist workflow verified three. Every successful repair in this matrix occurred on its first proposal. The extra success in the feedback configuration therefore cannot be credited to retry feedback. Deployment on larger programs remains untested.

## Why 31 historical proposals were rejected

I paired each rejection with its actual repair response, original file and attempt number. The old protocol accepted JSON containing old and new text. The host created the unified diff and chose its path. All 31 rejected responses decoded as JSON. Neither malformed diffs nor incorrect file paths explained a rejection. [Per-attempt classification](../experiments/sprint/rejections.json)

| First applicable cause | Rejections | Interpretation |
|---|---:|---|
| Trailing newline in a source field | 14 | The line protocol rejected a conventional line terminator. Eleven bitcount responses also proposed an equivalent loop guard that would leave the bug intact. |
| Unchanged replacement | 11 | The response returned the same text for old and new. Explanations sometimes described a problem the edit failed to address. |
| More than one changed line or a line-count change | 6 | The requested one-line scope excluded the proposed rewrite. |

The categories above partition the 31 rejects. Across overlapping symptoms, 13 were unchanged after newline normalization, seven exceeded the one-line scope and eleven supplied an old block with no exact match. All eleven matched source text after indentation was ignored. For the 20 locatable normalized replacements, 16 compiled and four raised a syntax error. The original parser rejected these four before reaching any syntax check. Compilation status could not be established by replacement for the other eleven. This distinguishes parser brittleness, invalid location, invalid Python and unhelpful model output.

## Interface comparison

All interfaces must produce exactly one changed function-body line. Function replacement must preserve the rest of the definition. The final validator compiles without executing candidate code, rejects an unchanged syntax tree, and creates the diff against the original file. All execution occurs in Docker.

On the three development tasks, across two seeds, the original text-pair interface, numbered-line interface and whole-function interface each produced **0/6 valid, 0/6 verified**. The function responses included placeholders for a corrected definition. Numbered-line responses still supplied the wrong indentation, a newline or a multiline block. The development-only amendment added a source-statement enum and made the host supply indentation. It produced **4/6 valid and 4/6 verified**, repairing gcd and bitcount at both seeds. Parentheses still received a multiline proposal. All original development observations were retained. [Selection protocol](../experiments/sprint/PROTOCOL.txt) | [Development responses](../experiments/sprint/interfaces)

Across the primary four-mode matrix, **84/126 proposals (66.7%)** passed the stricter validator. Of these, 27 repeated an earlier executable candidate. The host executed 57 distinct proposals within their respective trials. The original audit applied **19/50 (38.0%)**. The two campaigns differ in prompts, budgets, tasks and retry composition. The difference is descriptive. The matched single-shot interface controls below address the interface comparison directly.

### Matched single-shot controls on the 17 held-out tasks

| Interface | Valid / returned proposals | Verified / scheduled tasks |
|---|---:|---:|
| Original exact text pair | 5/17 (29.4%) | 1/17 |
| Whole-function replacement | 2/16 (12.5%) | 0/17 |
| Selected statement | 13/17 (76.5%) | 3/17 |

The same local model, inference seed, contract, public baseline, one-call allowance, strict validator, private cases and 512-token ceiling were used. Prompt instructions and output schemas varied by interface. The controls were run after the primary experiment and did not affect selection. Against the original text protocol, statement selection raised syntactic validity by **47.1 percentage points** on these tasks and produced two more verified task outcomes. Task outcomes were not a strict superset: the old interface repaired get_factors while statement selection solved bucketsort, sieve and to_base. The old interface can use surrounding context to address repeated statements.

One whole-function request on find_in_sorted produced a local Ollama HTTP 500 reporting its token-repeat limit. The first control run stopped there. The resumed campaign preserved completed observations, retried the request, and recorded two further HTTP 500 responses. No proposal was returned. It is excluded from the validity denominator and included as an unsuccessful scheduled task in the operational success rate. The two returned valid whole-function proposals failed semantic verification. [Raw controls](../experiments/sprint/interface-controls)

## Primary results

All 17 held-out tasks reproduced a public failure. The seed-17 matrix contains 68 runs. Each shares the same model digest, private split, 512-token generation ceiling, temperature zero and pinned Docker image with its comparators. The model receives the contract, buggy function and passing and failing public rows. Additional roles draw from the same remaining budget. Input tokens and actual output tokens are reported separately. [Raw matrix](../experiments/sprint/trials) | [Metrics](../experiments/sprint/summary.json)

| Mode | Valid proposals | Verified tasks | False acceptance / graded | Mean attempts | Mean / median seconds | Input / output tokens |
|---|---:|---:|---:|---:|---:|---:|
| Single-shot | 13/17 | 3/17 | 0/3 | 1.00 | 2.87 / 3.02 | 4,149 / 761 |
| Iterative feedback | 23/35 | 4/17 | 0/4 | 2.06 | 4.74 / 4.56 | 10,591 / 1,590 |
| Specialists without tester | 24/37 | 3/17 | 0/3 | 2.18 | 8.98 / 8.84 | 20,541 / 3,286 |
| Full workflow | 24/37 | 3/17 | 0/3 | 2.18 | 9.30 / 8.92 | 21,002 / 3,399 |

| Category | Tasks | Single | Feedback | Without tester | Full |
|---|---:|---:|---:|---:|---:|
| Sorting | 3 | 1 | 2 | 1 | 1 |
| Numeric | 4 | 2 | 2 | 2 | 2 |
| Search | 2 | 0 | 0 | 0 | 0 |
| Selection | 1 | 0 | 0 | 0 | 0 |
| Sequence | 4 | 0 | 0 | 0 | 0 |
| Combinatorial | 3 | 0 | 0 | 0 | 0 |

At least one workflow verified bucketsort, quicksort, sieve and to_base. The full workflow gained quicksort and lost bucketsort against single-shot, tying the remaining 15 tasks. Its mean latency was 3.24 times single-shot and it used 4.47 times the generated tokens. On edits eligible for regression measurement, single-shot preserved previously passing examples in 10/12, feedback in 11/13, and each specialist configuration in 11/14. The denominators exclude malformed and duplicate edits and tasks lacking a passing baseline case.

**Uncertainty.** A paired task bootstrap gave a 95% descriptive interval of -17.6 to +17.6 percentage points for full minus single-shot and -17.6 to 0 for full minus feedback. Every observed full/no-tester pair tied; resampling this sample cannot reveal differences on unseen tasks. On the four preselected repeat tasks, all four modes verified 0/4 at seed 29. Those repeated measurements were excluded from the primary rates. Selection by supported contracts limits claims about the broader benchmark.

## What happened inside the workflow

- **Investigation.** Eleven of 17 primary full-workflow investigator responses echoed their instruction verbatim. The repair role received little localization information in those cases. On bucketsort the specialist workflow rewrote the loop with range(k) while leaving count unbound. No independent investigator-only ablation supports a claim about its marginal benefit.
- **Repair and review.** Retry context retains the original passing and failing rows, the exact previous proposal and the validation error or observed mismatch. Review is reserved for executable failures with remaining budget. The full workflow still repeated a failed executable edit on nine tasks. Stopping there avoided nine repeated executions and forfeited the possibility that a later attempt could recover. Twelve reviewer calls produced no verified recovery. For get_factors, the two identical return statements illustrate a representational cost: the unique-statement enum cannot select either occurrence directly.
- **Testing.** The original sprint tester runs only after a candidate passes public and retained probes. Three tester calls produced zero admissible inputs. Quicksort returned numbered examples with expected outputs, sieve returned scalar strings, and to_base echoed instructions. Filtering prevented these malformed inputs from becoming evidence. All 17 full/no-tester verdicts matched. The live Docker integration test separately demonstrated a generated counterexample rejecting a publicly passing candidate and guiding a successful retry using scripted model outputs.
- **Remaining invalid edits.** Among the 42 invalid primary proposals, 19 failed the one-line change check, 16 failed Python compilation, six changed no syntax and one supplied multiple statements. The validator caught the malformed candidates before execution. An executable proposal can still have incorrect semantics or fail to terminate.

### Native-argument tester follow-up

A separately labeled 17-task full-mode repeat replaced JSON strings inside JSON with native objects keyed by the public function parameters. The host kept the same domain, overlap, deduplication and oracle checks. Three tester calls supplied **three admissible inputs**, versus zero in the primary arm. All three new cases passed. All 17 trial verdicts stayed the same, including the three verified repairs. Mean time was 9.08 seconds and median time was 8.75 seconds, with 21,015 input and 3,488 output tokens. This provides evidence for a more usable tester interface. It provides no evidence of improved correctness. [Typed trial records](../experiments/sprint/typed-tests) | [Follow-up metrics](../experiments/sprint/followups.json)

## Reproducibility and evidence

The final automated suite passed 74 tests with live Docker enabled. It covers all 17 new oracles, equivalent-output contracts, one-line scope, syntax rejection, typed tester arguments, and a counterexample-driven retry. [Test output](../experiments/sprint/tests.txt)

The study used 20 pinned QuixBugs functions, three for development and 17 for task-held-out evaluation. Only buggy modules were loaded. Expected results come from bounded host oracles or contract-aware comparators. The host checked its oracles against 76 in-domain examples out of 144 published upstream vectors and found zero mismatches. Possible-change had no upstream example within this bounded domain. Its hand-checked example remains in the test suite. The published vectors were consulted after freezing the primary campaign and never entered prompts. [Oracle checks](../experiments/sprint/oracle-check.json)

All 13 verified patch files in the 84-run matrix were independently applied with Git and regraded using Docker. They passed their original held-out suites again. These are 13 patch artifacts across four distinct algorithms. The replays add no new test inputs. [Replay results](../experiments/sprint/replay.json)

To reproduce, use the setup in the README and commands in the evaluation guide. The archived runner reproduces the exact code fingerprint of the primary traces. Analysis rejects incomplete or mismatched matrices. Historical records are preserved under experiments/audit. [Evaluation guide](EVALUATION.md) | [Artifact inventory](../experiments/sprint/README.md)

## Readiness assessment

**7.5/10 for a measured AI engineering portfolio project.** Engineering and reproducibility earn 3.5/4 for sandboxed grading, retained failures, independent replay and matched controls. Experimental design earns 1.75/2 for task separation, paired evidence and a limited repeat. Demonstrated repair value earns 0.75/2: only four of 17 held-out algorithms were solved in the primary workflow matrix. Interview defensibility earns 1.5/2 for transparent failure attribution and scoped claims. Task applicability, agent effectiveness and generalization remain open.

The main limitations are the single small model, developer-selected short algorithms, finite oracle domains and a one-line interface that excludes ambiguous locations and indentation changes. A better next experiment would distinguish duplicate source lines by stable occurrence, compare typed probes to deterministic probes, and reserve fresh tasks for subsequent prompt changes.

## Three resume bullets

- Built a local LangGraph and Ollama program-repair system with compile-checked one-line edits, resource-limited Docker execution and independent grading across 20 QuixBugs development and evaluation tasks.
- Ran 84 paired workflow trials across 17 held-out algorithms and a four-task repeat, measuring patch validity, verified repairs, false acceptance, inference tokens and latency.
- Investigated all 31 historical patch rejections and independently replayed 13 verified patch artifacts across four held-out algorithms; measured 4/17 verified repairs with iterative feedback and 3/17 with four specialist roles.
