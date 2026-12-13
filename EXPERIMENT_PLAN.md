# Experiment plan

Pair runs by task, seed, model digest and sandbox image. Compare single-shot repair, iterative feedback, full multi-agent repair and the full workflow with test generation disabled. Fix temperature, context length and total output-token ceiling per run. Single-shot gets one proposal. Report actual input and output tokens separately since prompts differ.

Freeze independent grading cases before inference and keep them disjoint from public and proposed inputs. Reject generated inputs outside the declared domain. Retain valid counterexamples across attempts. A reviewer comment can guide a retry, but test results determine acceptance.

Report verified repairs divided by reproduced tasks, publicly passing candidates failing held-out grading divided by publicly passing final candidates, preservation of originally passing examples, attempts and wall time. Report infrastructure failures separately. Persist individual runs before aggregation. With one pilot task, publish descriptive observations only. Public benchmark exposure during pretraining remains possible.

For broader evaluation, add per-task contracts and independent oracles, lock splits before model selection, and report paired per-task outcomes. Evaluate a separately identified BugsInPy subset after the small-function runner supports project dependencies.
