# Sprint evidence

The frozen-runner.zip archive contains the package that produced the 84 primary and repeated sprint records. Its ordered Python source bytes reproduce the code fingerprint in those records. The current checkout also supports the later native-argument tester experiment. Legacy pilot and audit records are in their original directories.

Directory meanings

- interfaces contains the 24 development observations, including all failed candidates.
- trials contains 68 primary observations and 16 repeat observations, plus the accepted patch artifacts.
- interface-controls contains post-selection single-shot controls on the same 17 tasks. A local HTTP 500 interrupted the first run at find_in_sorted/function. Completed pairs were preserved, and this pair was retried. Transport errors in resumed observations are recorded where encountered.
- typed-tests contains the exploratory repeat of full mode with native named argument fields for test generation.
- oracle-vectors contains published input/output examples downloaded at QuixBugs revision 4257f44b0ff1181dedaedee6a447e133219fcebf for evaluator-only post-freeze cross-checking. These files never enter model context. They retain the upstream license in fixtures/LICENSE.
- rejections.json maps each rejected historical proposal to its original trace and attempt, with overlapping symptoms and static syntax checks where the edit could be located.
- replay.json reports independent Git application and Docker regrading of accepted matrix patches on the frozen splits. Replays are repeatability checks, not additional independent repairs.

Run from the repository root using Python 3.11 and the pinned dependency file. The model, Docker image, case split and run protocol are identified in the raw traces. The broader study reuses the local machine and runtime setup described in experiments/audit/ENVIRONMENT.md.
