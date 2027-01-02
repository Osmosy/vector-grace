<p align="center">
  <a href="./README.md">Русский</a> · <strong>English</strong>
</p>

# Vector Grace

[![Ecosystem: Vector](https://img.shields.io/badge/Ecosystem-Vector-blue.svg)](https://osmosy.github.io/)

![Vector Grace](assets/logo.png)

**GRACE (Graph-RAG Anchored Code Engineering)** is a methodology for navigating LLM agents through a code base via contracts, semantic markup and a knowledge graph. Assembled bit by bit from Vladimir Ivanov's Telegram channel "AI Projects".

_This is the English overview of the repository; the reference documents it links to are currently in Russian._

> **Status.** This is an unofficial compilation based on the public posts of the GRACE author, Vladimir Ivanov (Telegram channel “AI Projects”). The GRACE name is used with a link to the public source, which the author accepts (December 2026). The author does not participate in this repository and does not maintain any public GitHub projects with GRACE. Earlier versions of this repository's skills derived from the community implementation osovv/grace-marketplace — built on GRACE 1.x markup copied from screenshots of a 2025 article. The author does not maintain it, did not permit the use of the name, and it does not credit the source; in his view (December 2026) it is outdated and misleading, and its markup only wastes tokens on current models without benefit. On 2026-12-19 that skill set was removed; the remaining skills are written here on top of `tools/grace7` — see [NOTICE.md](NOTICE.md). This repository's license covers the compilation, not the methodology.
>
> **Currency.** The author's current version is GRACE 7 (late 2026). Function and block markup `START_BLOCK`/`END_BLOCK`, `knowledge-graph.xml` and flat logs from early materials are outdated: in the author's view they only waste tokens on current models without benefit. The repository no longer has skills for them. What is outdated and what replaced it — [references/grace-evolution-and-deprecations.md](references/grace-evolution-and-deprecations.md). Every new reference file has an “Up to date as of” line: six months is an eternity in AI.
>
> **Sources.** According to the author, the cutting edge of this topic is mostly closed: large companies do not publish such solutions, and you cannot simply search for them. So claims here are of two kinds: verified against open sources — the code and docs of Rattle, Meta's code-proof, Forge — and the author's observations that cannot be checked yet; the latter are marked as his assessment. The repository's own measurements (`experiments/`) are kept separate from synthetic examples.

## What's inside

| File | Content |
|------|---------|
| `SKILL.md` | Core of GRACE — workflow, PCAM, Controller/Worker, profiles; what is in force in GRACE 7 and what has moved to legacy |
| `references/grace-evolution-and-deprecations.md` | **Start here.** Timeline 1.x → 2.0 → 7, table of obsolete things (what, why, what replaced it, when the old one is still justified), migrating a legacy project |
| `references/grace-log-envelope.md` | JSON log envelope: schema, classifiers, parallel processes and lost records, the log as one database with code and requirements, metrics computed from the log, active log and archive, ETL phase tables, requirements KPI, where to store the log, Pandas/SQLite "in one motion", ECS/OTel, the trade-off about the "secret language" of agents |
| `references/analytics-process-prototypes.md` | Analytics with AI through prototypes: five steps, a round of agent objections, "watch, don't read", why Agile came back |
| `references/brainstorm-and-rubrics.md` | Brainstorming and rubrics: what the author said (2026 post, July and September 2025 articles), questions for discussion, RaR categories, techniques against noise and bias, Goodhart's law, questions to the author |
| `references/specification-questions.md` | What the request leaves out: the author's essay (31 December 2026) checked against its sources; `kind: missing` — only a human may supply absent data; a second round of questions |
| `tools/rubric/` | Rubric for brainstorming: freeze before variants, judge assignments in different orders, counting by code, a calibration variant, human collapse, a library of broken ideas (`python3 tools/rubric/rubric.py lint\|freeze\|plan\|score\|collapse`), 23 tests |
| `references/requirements-claim-graph.md` | Claim graph: requirement → related claims → expected data or targeted review; `trace` matches the log against expectations itself; a measure of formalizability |
| `references/requirements-to-invariants-gap.md` | The "requirement → invariant" gap: the author's essay on the lessons of symbolic AI, code-proof at Meta; formalization as a recorded human choice, verification levels, semantic verdict |
| `experiments/semantic-judge/` | Semantic judge threshold from a measurement on forgeries rather than a constant: false acceptance, false rejection, 95% upper bound |
| `experiments/requirements-bridge/` | A measure of requirement ambiguity: divergence of independent formalizations on a shared scenario table ("reject overdue applications" — 6 of 11) and minimal pairs identical in intent — the method that found three bugs in the Rattle grammar |
| `references/forge-governance-layer.md` | Forge (from the essay discussion): a control layer over agents; what was confirmed in code and what was not; ADR in the header, `human:`/`agent:` in approvals, declared trust of a formal verdict, substrate, `gate`, `brief` |
| `references/rattle-formal-verification.md` | Rattle (Anthropic) and formal verification: the author's essay, checked against the Rattle repository; how Rattle and GRACE divide the work; what was taken into GRACE |
| `references/grace-threat-model.md` | GRACE 7 threat model: what is trusted, what is not, what a green check suite guarantees, known holes |
| `skills/grace/grace-red-team/` | Post-build auditor: looks for places where the header, evidence or report promise more than the code does; writes `docs/known-issues.md` |
| `references/chinese-models-and-small-requirements.md` | Author's addendum: Chinese models drift from markup and log rules, DeepSeek loses small requirements; a profile for DeepSeek/GLM/Qwen, trace requirement → module → evidence |
| `experiments/markup-stability/` | Protocol, runners and meter of markup and log stability across model runs (mean and minimum). Measurements 2026-12-19: without a linter DeepSeek v4.1 Flash 1.00/1.00 on all metrics, GLM 5.3 Flash — `consistent` 0.80/0.00 and `trace` 0.70/0.50 ([report.md](experiments/markup-stability/report.md)); second pass with `gate` in the loop — both models 1.00/1.00 ([report-lint.md](experiments/markup-stability/report-lint.md)) |
| `tools/grace7/` | Module header `<module-contract>`, link linter and strict profile (header = code), building `AGENTS.md` per folder, log envelope check, requirement trace, contract-weakening gate, sabotage, checker isolation, ADR decisions, a single gate and project brief, requirement formalizations with verification levels and a claim graph (`python3 tools/grace7/grace7.py --root <project> lint [--profile strict]\|agents-md\|log-check\|trace\|formalize\|contract-diff\|sabotage\|isolation\|gate\|brief\|db\|trend\|rollup\|faults\|acceptance-sheet\|acceptance-check\|passport\|claims`); log integrity and a joint SQLite database of log, code and requirements, 193 tests |
| `tools/grace7/examples/practice/` | Hands-on practice for newcomers (in Russian): four steps on the `mini` example, answers are checked by a command. Prompted by the author's essay on teaching (2 January 2027) |
| `references/grace7-author-article.md` | The author's GRACE 7 article (main public source): comparison with this repository, what he actually says about tests, what is and is not known about evidence catching bugs (Russian) |
| `references/project-passport.md` | Project passport: lifetime, cost of failure, logic and size decide how deep verification goes — none, light, full; warns when the project outgrows it (Russian) |
| `references/human-acceptance.md` | Human acceptance: "verified" is not "released"; a short question sheet for the analyst, what the agent may decide itself (Russian) |
| `references/build-or-adopt.md` | Build or adopt: the author's "one-day rule" (December 2026), where it does not apply, tracking rework after the first "done"; ADR template (Russian) |
| `tools/workplan/` | Work packages on top of the requirements registry: registry linter (each live requirement in exactly one package, agent proposes, human approves), package completion from `grace7 trace` rather than agent self-report, plan vs actual from the agent session log (`python3 tools/workplan/workplan.py --root <project> lint\|progress\|fact\|schedule`); network schedule with critical path and leveling over swarm constraints (human review windows, module locks, token budget), exported without requiring MS Project — MSPDI XML (opens in MS Project, ProjectLibre, GanttProject, P6), Markdown with Mermaid, CSV; 42 tests; see `references/work-packages-and-schedule.md` (Russian) |
| `references/grace-methodology-guide.md` | Full guide (~24K); sections on block markup, the graph and logs are legacy |
| `references/agent-project-viability.md` | Pre-check: when GRACE applies |
| `references/ax-tree-rules.md` | Semantic AX Tree for UI |
| `references/deepseek-math-analysis.md` | GRACE through a mathematician's eyes (5 principles, AAG, Belief State) |
| `references/perplexity-metric.md` | Self-Aligned Perplexity as a scientific metric |
| `references/grep-all-you-need.md` | PwC: grep vs vector search on chat history; what does and does not follow for code |
| `references/compact-overview.md` | A compact code overview for agents: the author's experience (2 January 2027), semantic compression by prompt, a size limit for `AGENTS.md` |
| `references/latent-reasoning-foundation.md` | Wang (2026): LLM Reasoning Is Latent + Berdoz et al. (ICML 2026): Reasoning Structure — the theoretical foundation of GRACE |
| `references/hidden-training-formats.md` | Hidden LLM training formats |
| `references/html-docs-for-ai-agents.md` | HTML documentation for AI agents — why HTML beats Markdown (essay by Vladimir Ivanov) |
| `references/fastcontext-slm-explorer.md` | FastContext by Microsoft — an SLM for code base search, separating exploration from solving (essay by Vladimir Ivanov) |
| `references/prompt-engineering-gpt55-outcome-first.md` | Prompt engineering for GPT-5.5 — outcome-first approach, personality, retrieval budget, validation (Pimenov's analysis) |
| `references/comfyui-dit-artifact-cleanup.md` | ComfyUI DiT artifact cleanup |
| `references/indra-ocr-cpu.md` | Indra OCR (1M parameters, ONNX, no GPU): tested on our slide 154 — 404 ms/page and all 18 numbers, but four with format defects; where it fits and where it does not, and the license limitation of the weights |
| `references/graphiti-temporal-memory.md` | Graphiti as agent temporal memory: workshop analysis verified against code — cloud clients and telemetry by default, search without a time filter, 13 MCP tools, installation pitfalls (no 0.31.0 on PyPI, httpx, Python ≥3.12 for FalkorDB Lite) |

### Testing, reliability and agent diagnostics

| File | Content |
|------|---------|
| `references/kun-chen-tdd-and-ground-truth.md` | ProgramBench: forced TDD vs a free approach (192 paired tasks, pass 52.4 → 48.8%, cost +55%, input tokens +112%) and agents switching to ground truth instead of tests |
| `references/unit-test-only-reward-degradation.md` | PreciseCoder: unit-test-only GRPO teaches edits to grow (3.94 → 8.28 lines) and hallucinating bugs in correct code (no-op 30.8 → 20.5%) |
| `references/rl-training-semantic-signals.md` | What signal coding models are actually trained on: MiMo-V2.6, GLM-5, DeepSeek DSec — reward hacking as separate engineering, critic rubrics on top of tests, zeroing confirmed hack rewards |
| `references/ebt-evidence-based-testing.md` | Evidence-based testing from life-critical standards: DO-178C (71 Level A objectives, 30 with independence; traceability to requirements), IEC 62304, Common Criteria EAL, formal methods from Floyd and Hoare to the B-method and Météor |
| `references/requirements-registry-rfc-culture.md` | Requirements registry in RFC culture (Crocker's RFC 1, 1969; RFC 2119/8174; immutability and the Obsoletes/Updates graph; the editor as an institution) — what it gives the new GRACE: the registry as the source of truth, the spec as a cache, drift as a change without an edge in the graph, a mandatory defeater on an evidence record, acceptance = re-running the checker |
| `references/semantic-invariants-soft-logic.md` | Semantic invariants and probabilistic logic: PSL/MLN as an existing framework, the difference under LLM atom extraction, an invariant as closure over transitions (not analyticity), a protocol for measuring false acceptances and rejections, separating "convention in the prompt" and "check afterwards", what is actually taken from life-critical (independence + trace record) |
| `references/sft-code-training-and-module-contracts.md` | Classical SFT of coding models (Code Llama, self-instruct: tests as a dataset filter) and the shift to per-module contracts instead of per-function contracts |
| `references/spec-has-no-status-in-context.md` | "It's ALL TEXT to it": the GRACE author's observation that a spec in the model's context has no status — analysis on our registry (39 promises, 316 transitions): five obligations were "proved" by agent drafts because the status was not recorded in a machine-readable way; where the status actually lives (kind, a predicate with sha256, defeater) and why "old practices to the dump" is only about the address, not the necessity |
| `references/kpi-inside-methodology.md` | KPI inside the methodology: cases, A/B and a requirement instead of a benchmark — three different acts of verification, noise measurement on 26 runs (Jaccard 0.41–0.69; positional effect not detected at MDE r = 0.15/0.19), a total-coverage KPI as a gate with an exit code, and the main danger — 100% can be met and lied about (five obligations green because of numbers in agent drafts); a skills shelf as a measurement: 1000 SKILL.md, 377 with code, 17 with test files |
| `references/grace-tests-as-logs-and-evidence.md` | Tests as filling logs and evidence per spec item (burden of proof, an evidence assert in the journal, non-fabricability of evidence) |
| `references/two-proofs-and-the-kernel.md` | Author's essay: two proofs in GRACE (a log record with the model's verdict vs a record with a predicate `sha256` and a re-run), which one the Lean reference literally applies to, why the guarantee rests on the reviewer's independence, not the graph, and seven measurable leaks with the order of closure |
| `references/duty-officer-control-loop.md` | Essay by Mikhail Malyshev (@tsingular) with additions by the GRACE author: "Digital duty officer" as a control loop on P&ID, JSON-LD and Lean 4 — four cybernetics questions before code (observability, controllability, stability, accountability), three principles as three different powers, ten loop failures (silence instead of normal, passport outside the rules, proof about the model instead of the system, incomplete ban on `sorry` and others) and ten points of v5 |
| `references/agentic-e2e-vs-scripted-tests.md` | Scripted E2E vs agent testing through MCP as a user; the balance of algorithmic and agent checks |
| `references/diagnostics-over-tests-dirty-data.md` | Diagnostics over rituals: dirty data, phantom records and JOIN dropouts (six green tests with corrupted output), LDD — reliability criteria as part of context |
| `references/anthropic-code-review-pipeline.md` | Anthropic's review pipeline for agent-written code: Find → Verify → Rank → Post, risk classes of human approval, merge queue vs current main, "incident → test for the checking agent"; separately — what is confirmed by documentation and what only by retellings, and where the promo smooths facts |
| `references/agent-tests-do-not-change-outcomes.md` | SWE-bench Verified, 6 models: the volume of self-tests does not change the outcome (all p > 0.05; DeepSeek −20 solved with 376 tests removed, p = 0.435), it changes the cost (input −49% for Kimi); analysis of discrepancies with the essay about "turning off tests" |
| `references/building-to-the-test.md` | Microsoft: 222 Playwright tests, Copilot CLI, 18 runs — without an oracle the library is incomplete but honest, with an oracle score 222/222 with a dead library; the authors explicitly separate this from reward hacking; the no-op ablation technique |
| `references/tdflow-human-vs-llm-tests.md` | TDFlow (EACL 2026): 94.3% with human tests vs 68.0% with self-tests, but 93.3% at BTR = 0 — authorship does not matter if the test is correct; BTR requires a gold patch and is unavailable in prod |
| `references/tddev-acceptance-oracle-closed-loop.md` | TDDev (20 web apps): TDD +15.5…23.7 pp for Sonnet, negative economics for Qwen (−2.36 pp/Mtoken); the oracle is closed on acceptance criteria; the paper has no "34–48%" and "25×" numbers from the retelling |
| `experiments/` | Reproducible runs for the analyses: `phantom-join/` (journal + criteria + evaluation in three states), `model-probe/` (how a model writes a module on its own). Run: `bash experiments/run_all.sh` |
| `registry/` | Requirements registry gate in code: spans by byte offsets, three classes of drift, checker re-runs, predicate measurement on planted defects (`python3 registry/grace.py --root <project> parse\|coverage\|drift\|replay\|measure`). Working example — `registry/examples/mini/`, tests — 46 |
| `PLAN-grace8-kernel.md` | Plan for the next kernel version: seven items (observation in the record, invalidation by `code_hash`, `kind=refute`, requirement coverage with a trend, `boundary` invariants, reviewer measurement on forgeries, `selfcheck` of the article) — each with an acceptance command, an expected exit code and a planted defect that must paint the check red |
| `skills/grace/grace-diagnostics/SKILL.md` | Skill: diagnostics first — reliability criteria in the journal, three verdict states, evidence per spec item (other skills are in `skills/`) |
| `skills/grace/grace-hypothesis-scan/SKILL.md` | Skill: hypothesis scanning before requirements are fixed — superposition of variants, injection of criteria by the analyst, collapse with a rationale, a list of rejected alternatives |

## Pre-merge check

There is no CI in this repository. The full check is `scripts/check_all.sh`: tests of `registry/`, `tools/grace7`, `tools/rubric`, all experiments and `gate` on the example with mandatory `trace` and `sabotage`. To enable it as a git hook: `git config core.hooksPath .githooks`.

To get CI on GitHub Actions, add the file `.github/workflows/check.yml` via the browser (the repository's agents have no right to create workflows):

```yaml
name: check
on: [push, pull_request]
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {python-version: "3.12"}
      - run: bash scripts/check_all.sh
```

## Key principles

1. **Primacy of intent** — the goal and the rejection of ideas belong to the human; requirements are refined on prototypes, not on paper
2. **Contract in the module header** — standard XML, a module up to ~800 lines; function and block markup is only a legacy profile
3. **Projections instead of a graph** — the graph is not stored as a file, the linter checks links, the agent gets the `AGENTS.md` of its own folder
4. **Grep-first** — agents look for exact strings in code; PwC (2026) compared grep with vector search on chat history, not on code
5. **Observability** — JSON log envelope with classifiers; evidence in the log with a field for independent verification
6. **Watch, don't read** — acceptance through visualization and the analyst's hidden UI

## Background

- Author of the methodology: Vladimir Ivanov (Telegram channel "AI Projects"); does not participate in this repository
- GRACE 7 (late 2026): XML module header, `AGENTS.md` projections per folder, JSON log envelope, the analytics-through-prototypes process
- GRACE 2.0 (May 2026, partially outdated): Doxygen for Python, Wenyan-prompting, GREP-hints
- Research: ETH Zurich (AGENTS.md −3%) — about project context files in the root; does not directly apply to `AGENTS.md` assembled from code headers per folder (see evolution). PwC — grep beats vector with inline results, on chat history
