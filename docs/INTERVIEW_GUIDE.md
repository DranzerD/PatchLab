# Interview guide

## Sprint walkthrough

Start by showing a historical rejection and its actual JSON payload. The model never had to produce a unified diff. Fourteen primary failures were caused by newline formatting, eleven by unchanged edits, and six by edits outside the one-line scope. Multiple symptoms can occur in the same proposal.

**Why keep the one-line requirement when comparing whole-function replacement?** It holds the repair class fixed. The function interface changes how the model expresses its proposal. The host still requires one changed body line and successful compilation. A function rewrite would test a different research question.

**What improved in the selected interface?** The model chooses a unique existing statement from an enum. The host owns location, indentation, diff creation and validation. This removed a source of representation error. Static validation cannot determine whether a proposed algorithm is correct.

**How do you recognize a useful extra agent?** Compare paired verified outcomes, token usage, latency and changed decisions. A tester that supplies inputs earns credit for an incremental catch only when those inputs reject a candidate that previously passed. An investigator explanation alone cannot establish better localization. Reviewer feedback has advisory authority.

**How do you avoid selection leakage?** Select the interface on three development tasks. Freeze the protocol before running the other 17. Report seed 29 separately because it covers only four tasks. The selected algorithms and bounded case generators still limit external validity.

**Which run should I show?** Start with the primary comparison and a verified patch replay, then inspect a syntactically valid proposal that failed execution or hidden grading. State the denominators before explaining the result. [Measured sprint findings](IMPROVEMENT_REPORT.md)

**Did the interface gain transfer to unseen tasks?** On 17 held-out algorithms, 13/17 single-shot statement edits passed validation and three verified. The text-pair control yielded 5/17 valid edits and one verification. The text interface repaired get_factors, where stripping indentation makes two return statements indistinguishable to the statement enum. The interface gain is measurable and has a concrete cost.

**Did feedback actually rescue four bugs?** All four successes under the feedback configuration happened on the first proposal. Under the fixed seed, separate mode runs can still produce different first outputs. Report the measured 4/17 rate and avoid claiming that retries caused it.

**Did fixing the tester improve correctness?** The original sprint tester generated no admissible inputs in its three calls. A separate full-mode run using typed argument objects produced three admissible inputs. No additional public-passing candidate failed those probes. Every task verdict stayed the same. This separates better input formatting from measurable decision value.

## Questions about the original audit implementation

A model can write a plausible change while preserving the original bug. PatchLab makes that failure observable. Start a walkthrough with one recorded baseline failure, follow the proposed edit into a disposable container, then show the independently graded patch. Use the [paired measurements](EVALUATION.md) when discussing the value or cost of extra model calls.

## Twenty questions to rehearse

1. **What does the user submit?** A registered task name. PatchLab loads the corresponding pinned buggy Python source, its public arguments and an oracle from a trusted registry. Supporting a new function requires a maintainer to supply a contract and tests.
2. **What is the smallest useful workflow?** Reproduce a failure, request one edit, apply it to a copy, execute the public examples, then grade a passing candidate on independent inputs. The single-shot baseline implements this entire path.
3. **How many models and agents run?** One local model serves four possible prompt roles. Actual call counts depend on routing. A rejected malformed repair can prevent both tester and reviewer from running.
4. **Where is the autonomy?** LangGraph controls deterministic branches and retries. The model has discretion over diagnosis, edits and input proposals. It has no shell, interpreter, filesystem tool, planner or handoff authority.
5. **How do roles communicate?** The host serializes selected fields into JSON prompts. Investigator output can influence the next proposal. A failing development result and advisory review can inform subsequent repair. Raw model text never directly changes graph routing.
6. **What makes this more than a prompt chain?** A candidate has to survive deterministic patch parsing, executable tests and hidden grading. New valid probes are retained across retries. Removing the model leaves a separately testable runner and grader.
7. **Why use LangGraph?** Conditional edges make invalid patches, failed development cases and terminal grading explicit. The present graph is small enough for a conventional state machine. The mutable dict and captured run objects make checkpointing difficult.
8. **How do you apply and roll back patches?** Match exactly one old block and allow exactly one replacement line. Generate a diff against the original fixture. Each retry gets a fresh source copy. The original file stays intact. The replay utility uses Git in a temporary directory.
9. **Who decides the expected output?** The trusted host calls math.gcd, int.bit_count or a parentheses-cancellation oracle. The tester proposes arguments. An invalid argument or a hidden overlap is discarded.
10. **How do you identify a real counterexample?** An in-domain input whose observed result differs from the oracle is a counterexample. To credit the tester with changing a decision, require all original public cases to pass and a generated case to fail.
11. **Can the reviewer block a patch?** No. It advises the next repair only after a failed executed candidate with retries remaining. A passing candidate goes directly to final grading, including when a reviewer might have disliked its style.
12. **Can executing a candidate hang the host indefinitely?** The tested infinite-loop fixtures terminated under the worker timer or container CPU limit. Outer timeouts, resource limits and bounded host reads address additional failure paths. Docker, host OS and runner availability remain dependencies.
13. **How private is the evaluation?** Models receive development evidence and no tools. Final cases run only after a candidate passes development. The worker sees its input batch, and the experimenter can read the published traces afterward. Fresh held-out splits are appropriate for subsequent tuning.
14. **Why use type-sensitive comparisons?** Python considers True equal to 1. The parentheses contract requires a Boolean. A Docker integration test deliberately returns integer 1 and checks rejection.
15. **What exactly is matched across baselines?** Task, public evidence, split, model digest, deployment, temperature, model seed and maximum output-token allowance. Role prompts and actual computation necessarily differ. Token counts and runtime therefore accompany accuracy.
16. **How would you interpret a zero false-acceptance rate?** It describes only candidates that reached final grading. A small or empty denominator carries little information about the strength of independence or coverage. The scripted overfitting test separately validates the rejection mechanism.
17. **What did the bitcount failure teach you?** A recorded repair replaced the loop guard with an equivalent comparison. The worker still timed out for positive inputs. A reviewer recognized the equivalent condition, but that insight failed to produce a working edit.
18. **Why can outcomes vary with temperature zero?** A seed and a model digest describe an intended inference configuration. Backend execution, hardware, model loading and prompt differences still matter. The traces contain observed responses and counters. Patch replay separates verification reproducibility from inference reproducibility.
19. **Why consider the simpler baseline for deployment?** The extra roles incur serial inference latency. The measured comparison gives no evidence of a general accuracy advantage. Use task-level paired results and actual call costs before paying for additional roles.
20. **What experiment would change your conclusion?** Freeze the pipeline, add unseen tasks with independent oracles, run several models and compare a matched deterministic probe generator. Separate investigator and reviewer ablations would isolate effects currently confounded by routing and model variability.
