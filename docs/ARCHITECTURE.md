# Component architecture

## Current repair path

The sprint entry point is `python -m patchlab.sprint`. It serves the 17 evaluation algorithms. The earlier three-task path remains available for audit reproduction. Both share the Ollama client, bounded Docker subprocess and pinned execution image. The sprint adds independent oracles for sequence, numeric, search, sorting, selection and combinatorial functions.

1. A structured LangGraph state carries baseline rows, diagnosis, previous failure, retained test inputs, candidate and status. The host reproduces every public case, including passing controls.
2. The investigator sees the contract, original function and observed results. The selected repair interface enumerates unique statements from the original function. The model selects one and returns its replacement. The host restores the original indentation and composes the diff.
3. Before execution, the host enforces exactly one changed body line, compiles the module without executing it, and rejects an identical function syntax tree. The interface excludes ambiguous statements and cannot express indentation-only fixes. Compilation catches syntax errors. It cannot determine whether a variable will be bound or whether a condition is equivalent.
4. A failed parse returns the proposal and precise error alongside the original baseline. A failed execution returns actual versus expected results. A reviewer can advise another repair after an executable failure when sufficient tokens and attempts remain. Duplicate executable candidates stop the trial before another execution.
5. The tester can act after a candidate passes public and retained tests. It gets the actual diff and previously tested inputs. The host admits up to four new, bounded, in-domain argument lists, filters held-out overlaps and evaluates trusted expectations. Only validated probes persist across retries. Final grading never feeds another repair.

The experimental --typed-tests option for full mode uses JSON objects with named arguments inferred from the public signature and public examples. The tester returns structured values directly. The host applies the same domain, deduplication, split isolation and executable grading checks. The original sprint arm, which asks for a JSON string inside each array element, remains reproducible.

The common ceiling is 512 generated tokens shared across all roles in a trial. Single-shot has one repair attempt and the other workflows have up to three. The dispatcher also stops after hidden grading, a duplicate, exhaustion or an unreproduced baseline. Spare capacity may go unused. Candidate code is executed only in Docker. For the new suites the worker serializes tagged results and errors. Host comparators support nested lists and multiple legal outputs, including any valid binary-search index and order-independent powersets.

[Interface comparison, role contributions and measured outcomes](IMPROVEMENT_REPORT.md)

## Historical audit implementation

PatchLab accepts a registered Python benchmark function selected by task name. A maintainer supplies its public inputs, independent oracle and type contract. The CLI reads the buggy source as text. The host never imports the fixture or evaluates the repair. The three supported functions are gcd, bitcount and is_valid_parenthesization.

## Model-facing roles

| Role | Reads | Returns | What consumes it |
|---|---|---|---|
| Investigator | Original source and observed public failures | Short assessment | Repair prompt |
| Repair | Original source, failure feedback, diagnosis and previous applied diff when available | Old and new source lines plus explanation | Exact-match patch parser |
| Tester | Candidate source and argument contract | Up to 12 argument lists | Host validates types, domain, duplicates and split overlap, then computes expected answers |
| Reviewer | Candidate diff and failed development rows | Short regression assessment | Next repair prompt, only when another attempt is possible |

These are serial, stateless roles served by one local Ollama model. None can call tools, browse files, choose an action or delegate. The engineering distinction from single-shot prompting is the closed execution loop. The host has exclusive authority to interpret proposed edits and inputs. LangGraph supplies routing. The graph state is a mutable dictionary carrying diagnosis, candidate, feedback and development verdict. Task inputs, cumulative probes, budget and trace are Python objects captured by node closures. This implementation has no checkpoint/resume or concurrency between nodes.

## Execution lifecycle

1. Reproduce every public example and preserve the initially passing subset. Stop when all pass.
2. Optionally investigate. Ask for one replacement against the original source. Validate exact unique context and exactly one changed line. Generate a unified diff in memory. An invalid proposal consumes a model attempt.
3. In full mode, validate and accumulate generated probes. Execute all public inputs and retained probes for every applicable candidate. Return failures to the next attempt. A reviewer can advise a retry after failed execution. A failed candidate is discarded, with no mutation to the fixture.
4. Once development cases pass, send a fixed private batch to a fresh container. Grade once. A hidden failure ends the trial. Store JSON and, on success, a standalone patch. Model calls never receive final-grade rows.
5. Each mode has a 2,048 generated-token ceiling by default. A request requires at least 32 remaining tokens. Single-shot has one proposal and other modes have up to three. Per-role caps and input-token totals differ. Transport errors produce an infrastructure verdict. Records are committed at the end of each trial.

## Execution boundary

The trusted host owns the mathematical oracles, split, filesystem, Docker CLI and verdict. The container receives source, entry point and current input batch over stdin. The printed answer list contains no expected values. The host checks output types as well as equality. Distinguishing integer 1 from Boolean true matters for the parentheses task.

Linux containers use an image digest, UID/GID 65534, read-only root, no bind mounts, loopback-only network, dropped capabilities and no-new-privileges. Limits include 64 MiB including swap, 12 PIDs, half a CPU, a two-second soft CPU limit and a three-second hard limit. The worker sets a 150 ms timer per input. The host bounds each output pipe at 16 KiB and waits up to 15 seconds before cleanup. A timer inside a Python worker is a diagnostic for ordinary algorithms. The process/container limits provide the outer boundary.

Candidate code runs in the same interpreter as the worker and shares state between cases. A worker crash or malformed batch fails the batch. The model receives public execution evidence. The final worker necessarily sees its inputs. Raw post-run records reveal final cases to human readers. Experiments should use a new frozen test campaign for future model or prompt selection. This is a local research runner for algorithmic defects. Production execution of hostile submissions would require an independently reviewed isolation design, stronger grader integrity and operational controls.
