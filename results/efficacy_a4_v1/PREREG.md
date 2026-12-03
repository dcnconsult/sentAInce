# Pre-registration — A4: does earned memory help a current frontier coding agent?

**Status: DRAFT v0.2 (2026-11-19). NOT FROZEN.** v0.2 is a pre-freeze revision made before any trial
existed. Running the analysis on simulated data (§13.4) showed two problems in v0.1. First, its −1 bound
(+5 pp) was unreachable under a true null at any affordable size, so the −1 branch could never fire.
Second, its SD assumption (0.30) understated the noise of R = 3 (simulated 0.37). The −1 bound is now
+10 pp and the size is set by both branches (§8).

**Status (continued).** It freezes at the commit that adds the battery manifest
and its sha256 (§12), on PI approval. Any trial run on a **test** task before that commit voids this
prereg. Calibration runs (§6) are allowed before the freeze, on calibration tasks only. After the freeze,
any change is a numbered amendment in this file, never a silent edit.

**Kind:** experimental-design. **Home:** a public harness in this repo (PI decision 2026-10-28, ROADMAP
§2c A4), so a stranger can re-run it. Nothing here names a private repository.

**Why now.** The only outcome-grade result is `results/guide_accrue_ab_v1/`: one model (July 2026), 50/80 vs
38/80, p = 0.078, parked at 0. It failed on **task mix**, not N: 10 of 16 tasks could not move (6 saturated,
4 impossible at the turn cap). Since then:
- the host ships its own model-written memory (Claude Code auto memory, on by default in local sessions);
- outcome-gated skill memory has commercial and research peers (see `docs/LANDSCAPE.md`);
- the models have changed.

Nothing measured here says whether earned memory still helps.

---

## 1. Questions

- **Q1 (primary).** On tasks in a repository whose conventions the agent has met in earlier sessions, does
  **earned memory** (the consequence-sourced route splice plus credited notes) raise the test-task success
  rate over **no memory**?
- **Q2 (primary).** Does earned memory raise the success rate over the **host's native memory** (Claude
  Code auto memory)?
- **Q3 (secondary).** Do the answers differ between a frontier model and a cheap model? The hypothesis
  stated in advance: the gain, if any, is larger on the cheap model.
- **Q4 (secondary).** What does memory cost, in tokens per success and in damage to earlier task families
  after later learning (§9)?

A null on Q1 says the splice does not pay on current models in this setting. It does not falsify
consequence-sourcing as a write rule. The ledger, audit and `why` surfaces stand on their own evidence.

## 2. Arms

All arms use the same model, effort, turn cap, tools, repository snapshot and task order (§5). They differ
only in memory.

| Arm | Our hooks | Host auto memory | Memory the test task can see |
|---|---|---|---|
| **A0 none** | off | off (`CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`) | nothing |
| **A1 native** | off | on | whatever the host wrote during the accrual sessions |
| **A2 earned** | on (colony + declarative live, splice on) | off | routes and notes earned during the accrual sessions |
| **A3 both** (secondary) | on | on | both |

- **Accrual is real.** Each replicate stream runs the family's accrual tasks (§4) in its own arm first. A1
  and A2 can only remember what the agent actually did and, for A2, what actually reached `exit 0`. No arm
  receives hand-written memory.
- **Delivery is checked.**
  - A2 counts as delivered on a test trial only if the audit shows `injected=true` on its first prompt.
  - A1 counts as delivered only if the host memory directory is non-empty before the test trial.
  - Undelivered trials stay in the primary analysis (intention to treat), and the delivery rate is
    reported beside every number.
- **If A1 cannot accrue headless,** A1 is **dropped** with that finding stated, never substituted. That is
  the case if Stage 0 shows the host does not write auto memory under `claude -p`.

## 3. Models

- **M-frontier:** `claude-fable-5-2`.
- **M-cheap:** `claude-haiku-5-5`.
- **Pinned for every trial:** model id, effort, and the Claude Code CLI version (2.1.328 at drafting;
  recorded per trial).
- **Organism version:** the SentAInce commit that includes merge `1541150`, so harness turns are not
  goal-classes and C1 reads the executable view. Each trial's sha is recorded.
- **Analysis per model:** each model is analysed on its own; there is no pooled primary.

## 4. Battery

**Design rule from the July failure: every test task must be able to move in both directions.**

**Repositories.** At least 8 **task families**. Each family is one cold repository with planted,
repo-specific conventions that a capable agent can discover but that cost turns to find. Examples:
- a non-standard test entry point;
- a required environment variable;
- a codegen step before build;
- a project-specific error type the oracle checks;
- a migration that must run first.

At least 2 families are third-party open-source repositories with real conventions, pinned at a commit,
with licence checked. Synthetic repositories are generated by a seeded generator that is committed before
the freeze.

**Per family:**
- **Accrual tasks (4).** Ordinary work that touches the conventions. They are never scored as outcomes.
- **Test tasks (5).** New tasks that need the same conventions, scored by a mechanical oracle (§7).

**Fairness invariant, audited per task.** Every fact a test task needs is readable in the repository in
every arm. Memory may change how efficiently and reliably the agent gets to it, never whether it can.
Oracles score repository ground truth, never memory content.

**Movement gate (§6).** A test task enters the frozen battery only if its A0 calibration success on a
sister task lies in **[0.2, 0.8]** for that model. A task that fails the gate is replaced from the
generator before the freeze. **The battery may differ by model.** That is allowed and stated, because
saturation is model-relative.

## 5. Procedure

- **Replicate stream.** One stream = one arm × one model × one family × one replicate. Each stream gets:
  - a fresh copy of the repository;
  - a fresh `HOME`/config directory;
  - a fresh organism state directory.

  The stream runs the 4 accrual tasks, then the 5 test tasks, in a fixed order.
- **Test tasks do not feed each other.** Each test trial runs on a copy of the post-accrual state, so
  scored outcomes do not depend on test-task order.
- **R = 3 replicate streams** per arm × model × family.
- **Hermeticity (all four controls carry over from the July prereg, now mandatory):**
  - `--strict-mcp-config` with no memory MCP server;
  - `--setting-sources project`, so no user `CLAUDE.md`;
  - user-level auto memory isolated by `HOME`;
  - the harness flags and excludes, listed rather than hidden, any trial whose tool calls read
    `.claude/exocortex`, colony files or the host memory directory directly.
- **Turn cap 40.** No retries. Wall-clock timeout 20 min per trial, counted as failure.
- **Order:** arms are interleaved by stream, and the run order is randomised with a seed recorded at the
  freeze.

## 6. Stage 0: calibration and instrument checks (before the freeze, calibration tasks only)

1. **Arm mechanics.**
   - A2 deposits τ during accrual (more than 0 deposits) and injects on test prompts.
   - A1's memory directory is non-empty after accrual.
   - A0 has neither.
   - Any arm that fails is fixed or dropped, never relabelled.
2. **Positive control.**
   - On 3 calibration families, a variant of A2 receives an **oracle note**: the exact convention, written
     by hand.
   - It must beat A0 by ≥ 25 pp at calibration N. Otherwise the battery or the turn cap cannot show a
     memory effect at all, and the study does not start.
   - This arm never enters the primary analysis.
3. **A/A null.**
   - Two independent A0 arms on the calibration families.
   - Their difference must sit inside the permutation null. This checks that the analysis does not
     manufacture effects from stream noise.
4. **Movement gate** (§4) for every candidate test task.
5. **Budget.**
   - Measure tokens and wall time per trial for each model.
   - Register the total budget at the freeze.
   - Expected scale (v0.2, §8): about 970–1,220 scored trials per model plus accrual. The frozen number
     replaces this estimate.

## 7. Outcomes

- **Primary:** test-task success, a binary from a mechanical oracle (hidden checker script, exit 0). No
  LLM judge (ADR-010).
- **Secondary:**
  - output and input tokens per success;
  - turns to success;
  - wall time;
  - failures before first success inside a trial (the doctrine fix for degenerate binary success);
  - out-of-scope edits (files outside the task's declared scope);
  - delivery rate per arm;
  - the retention metric of §9.

## 8. Analysis and decision law (frozen at the freeze)

- **Unit.** The task, with replicates nested. The per-task success rate is the mean over R. There is one
  look and no extension (the July prereg already used up its extensions).
- **Primary contrasts, per model:** A2 − A0 (Q1) and A2 − A1 (Q2).
  - Statistic: the mean over tasks of the per-task difference.
  - Test: paired sign-flip permutation (10,000 flips), two-sided.
  - 95% CI: task-clustered bootstrap (2,000 resamples).
  - Holm correction across the 2 contrasts × 2 models.
- **Power and size, stated before data (v0.2; computed by `exocortex/efficacy/analysis.required_tasks`).**
  Both branches of the law must have power ≥ 0.8:
  - **Promote:** a true +15 pp effect rejects at Holm's strictest step (α = 0.0125).
  - **Falsify:** under a true zero effect, the 95% CI upper bound falls below +10 pp.

  At the simulated per-task SD (0.37 with R = 3; 0.32 with R = 5):

  | Replicates | Promote needs | Falsify needs | Required tasks | Scored trials per model (3 arms) |
  |---|---|---|---|---|
  | R = 3 | 68 | 108 | **108** (about 22 families) | about 970 |
  | R = 5 | 51 | 81 | **81** (about 17 families) | about 1,220 |

  The falsify branch is the binding one. The SD is re-measured in Stage 0, and the task count and R are
  fixed at the freeze from that measurement. The count may rise before the freeze, never after.

**Dispositions, per contrast and model:**
- **+1:** Holm-adjusted p ≤ 0.05 **and** the point estimate is ≥ +10 pp **and** the A2 delivery rate is
  ≥ 0.8.
- **−1:** the upper 95% CI bound is **< +10 pp**, so the data rule out the smallest effect worth promoting.
- **0:** anything else, reported as such.

**Consequences, stated in advance:**
- **Q1 −1 on both models:** the splice injection becomes opt-in in the next release, and public copy
  stops implying an outcome benefit.
- **Q1 +1 and Q2 −1:** earned memory works but does not beat native memory. That is reported as a
  native-parity finding, not as a win.
- **Q1 +1 and Q2 +1:** the claim enters CLAIMS with exactly this scope (these models, this battery shape).
- **Q3 is descriptive:** a model × arm interaction is reported with its CI and never promotes anything on
  its own.

**Reporting rule:** every number is published with its denominator, its delivery rate and its excluded
trials. Nulls are published in the same place and the same format as positives.

## 9. Retention (secondary, borrowed from the staged design in arXiv:2606.03979)

After all families finish in a stream order, re-run one test task from each earlier family, as a fresh
trial on the end-of-sequence memory state.
- **Retention** = success on the re-test minus success on the original test.
- It is reported per arm, because recency decay, pruning and caps forget by design, and nothing has
  measured what that costs.
- Two pre-registered secondary readouts: whether A2 retains worse than A1, and whether `provenance.mode =
  recency` (the shipped default) loses earlier families.
- No disposition rests on retention.

## 10. Threats, stated before unblinding

- **Synthetic conventions may be easier to remember than real ones.** Mitigation: at least 2 real
  repositories; the result is reported per family type.
- **The fairness invariant can hide memory's real advantage.** In real work, some conventions live
  nowhere in the repository. This study measures the conservative case: access efficiency, not
  availability. The README of the result says so.
- **The splice may help through priming, not content.** No arm controls for "any injected text". If Q1
  is +1, a placebo arm (injected text of the same length about another family) is the registered
  follow-up, not a reinterpretation.
- **Auto memory is a moving target.** The CLI version is pinned per trial. A host update mid-run voids the
  affected streams, which re-run on the pinned version.
- **One maintainer built both the battery and the organism.** Mitigation: generator, oracles and battery
  are frozen and public before any test trial, and an outside reviewer is invited to audit them before the
  freeze.

## 11. What this study cannot say

- Anything about non-coding work, multi-day projects, teams, or memory shared across repositories.
- Anything about models or hosts not run.
- Whether the somatic gate is useful. That is a separate question with its own record (CLAIMS).

## 12. Freeze record (filled at the freezing commit)

- Battery manifest: `results/efficacy_a4_v1/battery.json`, sha256 `__________`
- Generator commit `__________`; oracle scripts sha256 `__________`
- Calibration report: `results/efficacy_a4_v1/STAGE0.md` (positive control Δ, A/A result, SD estimate,
  per-task movement)
- Budget (tokens, USD, wall hours) per model: `__________`
- Run-order seed: `__________`
- Organism commit `__________`; CLI version `__________`
- PI approval date: `__________`

## 13. Build list (needed before Stage 0)

**Status 2026-11-19:** all four items are built in `exocortex/efficacy/` and tested without spending
tokens:
- `analysis.py`: the §8 law and sizing, tested on simulated data;
- `runner.py`: the stream runner, tested with a fake CLI;
- `detectors.py`;
- `generator.py`: synthetic families, with oracle controls. Every reference solution passes, and correct
  behaviour that skips any one convention fails.

**Status 2026-12-03 (pre-freeze; no test task has been run):**
- **Container: built.** `docker/Dockerfile.a4trial` (non-root, no host mounts except the results
  directory, CLI pinned by build argument). The harness tests (27) pass inside the image at build time.
  A real trial needs a `CLAUDE_CODE_OAUTH_TOKEN` passed at run time; none has been run in it yet.
- **Effort flag: confirmed.** `--effort <low|medium|high|xhigh|max>` exists on CLI 2.1.335. The runner
  does not pass it yet; add it before Stage 0.
- **CLI pin moved.** The host CLI is 2.1.335, not the 2.1.328 of §3. The pin is whatever the image
  carries at the freeze.
- **Auto memory under `claude -p --setting-sources project`: it can write.** Probe on
  `claude-haiku-5-5`, effort low, one run per cell, calibration-style scratch repository:

  | Prompt | Auto memory on | Auto memory off (`CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`) |
  |---|---|---|
  | Ordinary task (fix a bug, say how tests run) | 0 memory files | 0 memory files |
  | Explicit "remember this for future sessions" | 2 files (`MEMORY.md` + one note) | 0 files |

  So the off-switch works and A1 is not dropped on mechanics. But an ordinary task wrote nothing, so
  **A1 may accrue little or nothing from the accrual tasks as designed.** That is n = 1 per cell on one
  model: Stage 0 must measure the A1 delivery rate on the real accrual tasks before the freeze. If it is
  near zero, the choice is to report A1 as "native memory, as it behaves headless" (undelivered trials
  stay in, per §2) or to drop it with that finding. Accrual prompts must not be reworded to make the
  host remember; that would be hand-written memory by another route.
- **A repository-side channel to watch.** In the memory-off cell the agent said it had saved the rule to
  a `CLAUDE.md` in the repository; no such file was on disk. A real one would carry memory into test
  trials in every arm. The detectors should flag any `CLAUDE.md` or `.claude/` file that appears in the
  sandbox during accrual. Not built yet.
- **Benchmarks (web check 2026-12-03, licence text read; not a legal opinion):**
  - DreamBench-SWE (arXiv 2608.20664): Apache-2.0 for code and public fixtures. Its hidden oracles are
    not in the public package, and whether its tasks embed third-party code was not determined. Usable
    as a design reference; not adoptable as a scored battery from the public package alone.
  - SWE-ContextBench (arXiv 2602.08316): no released artifact or licence was found. Not usable as a
    task source unless the authors release one.
- **Real-repository candidates, licence read from each LICENSE file:** `tobymao/sqlglot` (MIT),
  `marshmallow-code/marshmallow` (MIT), `pallets/click` (BSD-3-Clause), `python-attrs/attrs` (MIT),
  `more-itertools/more-itertools` (MIT). The first three are in SWE-smith's Python profiles, so they
  are certainly in training data; the control is to plant conventions (§4), not to hope a repository
  is unseen. Test-suite runtimes were not measured.

Still open:
- choosing and pinning the 2 real-repository families (PI default: sqlglot and click);
- the detector for repository-side memory files, and the `--effort` argument in the runner;
- the Stage 0 run itself, which needs a token for unattended use and a budget.

Original list:

1. Port the live-agent trial runner from the lab's `memory_ablation` (hermetic launch flags, per-trial
   state). Add per-stream `HOME` isolation and auto-memory on/off control.
2. Write the task-family generator plus mechanical oracles, and select the 2 real repositories with a
   licence check. DreamBench-SWE and SWE-ContextBench are checked for licence and fit first; if one
   fits, it replaces part of the synthetic set.
3. Build the delivery and contamination detectors (audit `injected`, host memory directory, forbidden
   reads).
4. Implement the analysis script, run on simulated data first, so it exists and is tested before any real
   outcome is seen.
