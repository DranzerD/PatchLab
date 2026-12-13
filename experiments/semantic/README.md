# Semantic sprint evidence

Previous campaigns remain in their original directories. The semantic runner writes to a new empty directory. Inputs, responses, per-case execution evidence, actual token counts and grades are in the JSON files. A verified trial also emits an independently applicable unified diff.

- PROTOCOL.txt records the task separation, model budget, seeds and development selection rule.
- failure-ledger.json covers every unsuccessful proposal in the preceding sprint's trials, typed-tester runs, development interfaces and held-out interface controls. It has a separate entry for the infrastructure failure.
- development contains 36 single-shot observations. The six tasks were deliberately recycled as development data. No result here estimates performance on unseen algorithms.
- final contains eight new tasks, including two Humanize extracts. Every model arm has two seeds. Mutation search is deterministic and runs once per task. The summary keeps those denominators separate.
- indent-sensitivity.json revalidates the existing development replies under consistent indentation normalization, without asking the model again.
- probe-study.json tests actual historical model patches that passed their public suites. It deduplicates by task and diff, then evaluates independent generated probes before reading a final grade into the result.
- replay.json records Git application followed by fresh Docker execution of the saved final patches.

## Provenance

The six algorithm fixtures originate in the buggy python_programs directory of QuixBugs commit 4257f44b0ff1181dedaedee6a447e133219fcebf. Only the grader imports PatchLab's oracles. The original license is in fixtures/LICENSE.

The two Humanize functions were extracted by Python AST source span from version 4.15.0, commit 2ddb5903cdc1c7e6eb6b083f4f99f73db50aecd9. Their bodies and docstrings are unchanged. A future-annotations import permits loading their original annotations outside the package. The bounded inputs use Python 3.11 standard-library dependencies in the pinned Docker image. The nonfinite formatting helper and project-wide integration are outside this extraction. Upstream regression provenance is PR 318 (empty natural_list) and PR 320 (negative mixed fractional). Humanize's MIT license is in fixtures/semantic/HUMANIZE-LICENSE.

[QuixBugs revision](https://github.com/jkoppel/QuixBugs/tree/4257f44b0ff1181dedaedee6a447e133219fcebf) | [Humanize revision](https://github.com/python-humanize/humanize/tree/2ddb5903cdc1c7e6eb6b083f4f99f73db50aecd9) | [PR 318](https://github.com/python-humanize/humanize/pull/318) | [PR 320](https://github.com/python-humanize/humanize/pull/320)

## Independent-check recovery

The Docker daemon was unavailable for the first ancillary execution after the final campaign. The original failed diagnostic outputs are in interrupted-checks. They are excluded from every reported result. Following the runtime health-check correction, the probe study, indentation sensitivity, buggy-program private check and Git replay ran again on a healthy engine. The primary manifest fingerprints the campaign runner. The post-campaign verifier fingerprint below identifies the additional runtime error handling used for final QA.

1edb3cafa4aedcc2202bb5e4b553cdc06cff9aa2cce2487c53bd889a954314e4
final-runner.zip contains the frozen final benchmark package and fresh fixtures, checked byte-for-byte against manifest.json. Use the current verifier for operational runs and the archive to inspect exact historical source.
