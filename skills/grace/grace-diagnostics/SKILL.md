---
name: grace-diagnostics
description: "Диагностика в первую очередь: критерии надёжности живут в журнале, вердикт считается по журналу, а тест проверяет доказательство. Использовать, когда модуль или пайплайн трансформирует данные (грязные данные, фантомные записи, выпадения на JOIN), когда набор тестов зелёный, а выход повреждён, когда нужна приёмка по пунктам требований, а не процент прохождения, или когда агенту нужно понять ПОЧЕМУ прогон дал неверный результат."
---

Reliability for an agent is raised by **context that carries the criteria of reliability** — not by the number of tests. A suite can be green 6 of 6 while the output is corrupted; a failure report that only says "assert failed" tells the agent nothing. This skill makes the run itself produce the context, and makes the verdict come from that context.

## Principle

- **Tests are event generators and evidence consumers**, not the carrier of acceptance. Acceptance is the verdict computed from the journal against criteria.
- **The journal is the primary artifact.** Machine-readable, staged, with inputs and outputs of every transformation step.
- **A criterion that is not in the context cannot be checked.** If the journal lacks a field, the criterion is *unverifiable* — fix the logging, not the criterion, and not with another test.

## When to use

- data transformation pipelines — dirty keys, phantom records, dropped JOINs, silent fan-out;
- "all tests pass, but the numbers downstream are wrong";
- acceptance "did we deliver every point of the RFC / change request", not "did the suite pass";
- an agent is asked to fix something and has no idea *why* it broke;
- before adding tests: check whether the journal even carries the criteria.

Pair with `$grace-verification` (how the module is verified) and `$grace-execute` (fixing open obligations: locate → prove → fix → guard). This skill defines what the run must *leave behind* so that proving and fixing are possible.

Nothing here waives the Prove-It rule of fixing in `$grace-execute`: a bug fix still needs a failing test first. The difference is *what the failing test can tell you*. Red without a criteria-carrying journal says "something broke"; red plus staged reconciliation, offenders and evidence says **why** — which is the part an agent actually needs to make a one-shot fix.

## Prerequisites

- `docs/verification-plan.xml` with `V-M-xxx` entries — criteria are derived from it, not invented per run;
- the module contract (GRACE 7: the `<module-contract>` header with `<log-codes>`; legacy: `MODULE_CONTRACT`, function contracts, `START_BLOCK_*` and `[Module][function][BLOCK_NAME]` markers);
- a run that can write a machine-readable journal (JSONL), ideally into the module's own directory.
- several writers: each launch has its own `proc`, `seq` is contiguous within it, the last record carries `run_end` — otherwise "no errors in the journal" may only mean the record was lost ([grace-log-envelope.md](../../../references/grace-log-envelope.md));

## Process

### 1. Turn criteria into artifacts, not prose

Each criterion gets a record: `id`, `stage`, `rule`, `why`. Keep them next to the code that is being judged. A criterion without `why` degenerates into ritual.

```json
{"id": "crit.completeness.join", "stage": "join",
 "rule": "rows_out >= rows_in - len(orphan_keys)",
 "why": "выпадение на JOIN: любая запись с ключом из справочника обязана дойти до выхода"}
```

### 2. Make the pipeline log per stage

For every transformation stage emit one event with: `rows_in`, `rows_out`, `unmatched` **by the same predicate the code uses**, `orphan_keys`, dimension duplicates with the fan-out multiplier, key-hygiene suspects (whitespace, case, homoglyphs, leading zeros, number/string mismatch), `sum_in` / `sum_out` / `delta` per numeric column, `distinct_keys_in` / `distinct_keys_out`, and an **offenders sample with full records** — counts alone give no context.

Plus the always-needed envelope — use the JSON envelope from [grace-log-envelope.md](../../../references/grace-log-envelope.md): `ts`, `level`, `module`, `event` (= `signal`), `cid` (= `correlation_id`), `req` (= `spec_id`), with the stage counters inside `detail`; add code version (commit hash) and environment to `detail` or to the run header record.

### 3. Evaluate from the journal only

The evaluator reads the journal and the criteria file — and has **no access to the source data**. If the verdict cannot be computed from the journal, the journal is too poor: that is a finding about observability, not a failure of the evaluator.

### 4. Use three states, never two

`ok` / `ALARM` / `unverifiable`. Unverifiable criteria are the **observability backlog** — publish the list of missing fields. Reporting `unverifiable` as `ok` is the same class of error as reporting "no data" as "no events".

### 5. Reconcile with the pipeline's own predicate

Recompute counts using exactly the code's predicate (same normalization, same types, same collation). A reconciliation that normalizes keys "correctly" while the pipeline does not will understate the loss. Then **decompose the residual** into known effects (fan-out inflation minus lost rows): a diagnosable residual is what makes a one-shot fix possible.

### 6. Attach evidence to specification points

Every requirement point gets an id (`spec.<domain>.<point>`). The run leaves an evidence line; the test asserts the evidence verdict:

```python
def test_set_params_changes_state_and_leaves_evidence(configured, trace):
    response = call("tools/call", {"name": "set_params", "arguments": {"a": 2.0}})
    assert response["result"]["isError"] is False        # business effect
    assert state.current()["a"] == 2.0                   # business effect
    assert verdict(trace(), "spec.mcp.tools")["signal"] == "ok"   # evidence
```

### 7. Keep the test three-layered

(1) drive the path and fill the journal; (2) assert the business effect; (3) assert the evidence for the spec point. Assertions read the journal, not the implementation's internal state.

### 8. Split the checking roles by cost

- **Algorithmic, per commit** (deterministic, cheap): criteria reconciliation, contract checks, linters, plus a **mutation control on the evidence assertions themselves** — remove the evidence line, the check must go red.
- **Agentic, per PR / release / event** (expensive, gives diagnosis): walk the application as a user over MCP / CLI / browser, then produce a report: steps, data slice, log lines with correlation ids, hypothesis, minimal repro, code and environment version. Target: the report alone must be enough for a one-shot fix.

Budget by consequence class: the full contour (traceability + independent evidence writer + formal invariants) where failure is expensive; the light contour (criteria in the journal + telemetry + a second agent cross-check) elsewhere.

## Evidence must not be forgeable

- the evidence line is written by a role **separated** from the author of the change (the DO-178C "with independence" analogue);
- the journal is append-only with a hash chain or signature — otherwise `"signal": "ok"` gets appended around the code;
- the verdict checks the **content** of the line (spec_id, inputs, code version, environment, time, correlation id), not its presence;
- every workaround an agent used to continue testing is reported as an open defect in a dedicated field and **blocks acceptance** until resolved — otherwise the advantage "hit a bug, worked around it, kept testing" masks defects;
- agentic acceptance needs an independent critic, or it degenerates into self-assessment — exactly the signal models learn to fake (overwritten tests, read expected outputs, `exit(0)`).

## The reviewer is a system too

A reviewer that is never measured drifts like any other agent. Treat it as a component with its own regressions, its own metrics and its own failure modes.

1. **Every incident asks "which layer should have caught this?"** The answer assigns work: if a criteria check should have caught it, the criteria were too weak; if a human reviewer was supposed to catch it, the finding was not surfaced loudly enough; if nothing could catch it, a new criterion (and its journal field) is missing.
2. **Incidents and rollbacks become regressions of the reviewer, not only of the code.** Each one turns into a standing case the reviewer must flag — run as part of the reviewer's daily checks. A reviewer that keeps missing a class of defect is a broken check, not a bad day.
3. **Measure the reviewer separately from the product.** Track its false-positive share and the number of review rounds (median and 95th percentile) apart from pass rate and reverts. Without this, a noisy reviewer gets switched off wholesale, or kept forever because nobody can see what it costs.
4. **Review loop discipline (prevents agent ping-pong).** After three rounds the reviewer must ask the author to reconsider the approach instead of re-raising the same points. Once the first passes are done, review only the **new** diff. Never repeat an already-posted finding. Flag the **class** of defect so the author fixes every instance, not one line. One observed agent CLI PR spent 50+ rounds overnight, and the majority of repeats came from the first pass rather than from new bugs.
5. **Approval is bound to a commit, and merge re-checks against the current main.** Anything that changed after approval — including a rebase onto a newer main — needs re-approval. A verification that was green on an older main is not verification.
6. **Keep the reviewer's own instructions out of reach of the change.** Guidance files (`REVIEW.md`-style, criteria files, AGENTS.md) are read from the base/default branch and never from the pull request's own diff; otherwise a change can rewrite the rules it is judged by.

## Common Pitfalls

- **Reconciliation that normalizes "correctly"** → recompute with the pipeline's own predicate; otherwise the loss is understated (observed in a runnable demo: 7 of 8 matched and 500 lost instead of 6 of 8 and 525 lost).
- **Reporting `unverifiable` as `ok`** → keep three states and publish the unverifiable list as the backlog.
- **Criteria kept in prose** → store `id/stage/rule/why` in a file the evaluator reads; an evaluator that needs the source data hides a journal gap.
- **Evidence written by the same agent that wrote the change** → separate the writer role; self-assessment is what gets faked.
- **Agent workarounds silenced** → a mandatory `workaround` field that blocks acceptance.
- **Trusting a green suite after touching a pipeline** → run the criteria; corrupted output passes every shape assertion (file exists, table non-empty, keys known, values positive).
- **Fixing a criterion by writing another test** → if a field is missing from the journal, fix the logging.
- **Logging everything instead of staged counters** → context has a price; log counters, sums, dividers and an offenders sample.
- **Acceptance measured by pass rate** → measure the share of specification points that have valid evidence, plus a diagnostic report without open workarounds.
- **Incidents fixed in the code but not in the reviewer** → each incident becomes a standing case of the reviewer; otherwise the same class of defect returns.
- **Reviewer metrics not tracked** → track false positives and rounds separately, or a noisy reviewer is either switched off wholesale or kept forever.
- **Approval surviving new commits or a rebase onto a newer main** → bind approval to the commit hash and re-run the criteria at merge.
- **Review instructions read from the changed branch** → take `REVIEW.md`-style guidance and criteria from the base branch only; a change must not rewrite its own judging rules.

## Runnable example

`experiments/phantom-join/` in this repository: `demo.py` (six green happy-path tests on corrupted output), `run_log.py` (writes only the journal; `--orphan-amount` adds one field), `criteria.json`, `evaluate.py` (three-state verdict from the journal alone). `bash experiments/run_all.sh` reproduces both modes.

## See also

- `references/diagnostics-over-tests-dirty-data.md` — phantom records, dropped JOINs, LDD and the criteria experiment;
- `references/grace-tests-as-logs-and-evidence.md` — tests as journal fillers and evidence per spec point;
- `references/agentic-e2e-vs-scripted-tests.md` — what to do with scripted E2E scenarios, and the algorithmic/agentic split;
- `references/unit-test-only-reward-degradation.md` — why "tests as the goal" degrades quality even when pass rate holds;
- `references/anthropic-code-review-pipeline.md` — the review pipeline this section borrows from (Find → Verify → Rank → Post, risk tiers, merge queue, incident-to-regression), with what is documented and what is only reported.
