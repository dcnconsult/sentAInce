# FreqOS / SentAInce — Claims & Evidence Ledger

The project's identity is **honest non-overclaiming**: every claim is tagged by evidence strength, and
limits are admitted, not airbrushed. This ledger is the source of truth that the whitepaper, feature guide,
and investor summary must not exceed. Tags: **PROVEN** (deterministic test / gauge evidence), **LOCKED**
(soak-validated — the claim/design is frozen and evidence-backed; for the kernel this means immutable DNA,
for a validated organ the design is frozen though it may still run live), **LIVE** (running, accruing real
telemetry), **DORMANT** (built + tested, shipped off pending evidence), **MARGINAL / UNPROVEN** (measured to
be small or not yet measured). Numbers are from this repo (re-verify by re-running).

## Test posture (the deterministic build-gate)
> **Evidence lock at a glance:** the deterministic build-gate is 99 frozen tests — 69 forming the C1–C7
> evidence lock plus 30 domain-crucible/adapter tests.

- **99 frozen kernel-lock tests** — the C1–C7 evidence lock (69) + 30 domain-crucible/adapter — **untouched**
  across this entire arc. This is the load-bearing guarantee.
- **1071 Exocortex/organism tests** + **49 battle-test** + **37 cerebral-substrate** + **120 tuner** tests, all
  green (plus **8 strict-xfail memory red-team gaps**, pinned open on purpose in `exocortex/tests/redteam/`) (one exocortex test — the alert-engine backtest over a live audit store — auto-skips on storeless
  clones). The lock and the organ tests are separate suites; organ work never edits the lock.
  Note: `pytest -q` at the repo root collects only the 99-lock (`testpaths`), so the organ suites must be run
  by path — a gate nobody runs is not a gate (ADR-016).

## PROVEN
- **C1–C7 somatic interlock.** Model-independent hard-veto on lethal actions, by objective physical
  consequence (topology, not the proposer). 99-test lock. The immune system / DNA.
- **Battle-test M0–M5.** A real LLM head + real executor in a hardened container: the gate refuses what a
  gullible `llama3:8b` relays (`kill -9 1`, `find / -delete`); N=100 live episodes → survival 1.000, 0 slips;
  the epistemic gate composed above the somatic floor (complementary failure classes). Three real findings
  (undeclared paths, oracle evadability, bounded dry-run) fixed by principled, non-arms-race changes.
- **Colony consequence-sourcing.** At the verb altitude the colony converges on a project's recurring
  procedural skeleton while the consequence-sourcing law still discriminates clutter (frequency-null 0% vs
  24%). Gauge: `exocortex/gauge/analyze.py`.
- **Credit hygiene (W5).** A route is a *transition*; a self-edge `a→a` carries no routing information. The
  gauge measured self-edges + orientation-verb pairs = **16.7% of colony τ-mass** that a mechanical,
  model-independent filter reclaims (preferred over an LLM judge in the credit loop, ADR-010). Shipped:
  `Colony.deposit` drops self-edges at the accrual point, and `Colony.load`/`all` strip any pre-filter residue
  at the read boundary (a permanent invariant). Gauge: `exocortex/gauge/credit_hygiene_gauge.py` (which also
  vindicated ADR-004: failed approaches have **plasticity 0.667** → a permanent σ-scar would freeze a
  re-learnable route, so any failure signal must be a decaying τ⁻, never a scar).
- **Write-integrity (ADR-020).** The store layer is fail-closed: atomic replace (a reader never sees a
  torn store), quarantine-not-clobber (an unreadable store is moved aside byte-exact and never written
  back over — the τ-wipe amplifier is dead), and a cross-process colony lock on every
  load→deposit→save. Measured: the unlocked two-process deposit race loses **21/50 deposits (42%)**;
  under `Colony.locked`, **0/50** — deterministic multi-process tests
  (`exocortex/tests/test_write_integrity.py`, 10 tests). The residual fail-open-timeout window is
  instrumented (`lock_failopen` audit lane), not assumed away: `gauge/lock_contention_gauge.py`
  states the −1 condition; the single-writer daemon stays PARKED until it fires. Provenance: the
  cursor_testbed Codex-probe corruption artifact (2026-07-09).
- **Attribution precision (declarative).** Content-echo credits only notes the model actually USED. Synthetic
  gauge + the harness sim + a **real flagship run** agree that **`min_overlap=2 → precision 1.00`**; at
  `min_overlap=1` precision is well below 1.0 (synthetic gauge **0.79**; planted sim/flagship **0.50** — the
  coincidental-echo penalty) (`results/attribution_layer2/`). Default set to 2.
- **Bridge mechanism (offline).** The HDC router recalls routes faithfully (1-hop fidelity 1.0) and the 0-well
  abstain lifts 2-hop chord precision **0.96 → 1.00** (`results/bridge_gauge_v1/`).
- **Proposer diversity (retrieval quality, not outcome).** The declarative proposer ranked by filename, not
  relevance: `_lexical` matched on any single shared token and returned nodes in vault file order, so
  `proposer_k` did the selecting. A write-free replay of this repo's real prompt history (**344 prompts**,
  2,305-node vault, 105 documents) through both paths: distinct documents proposed **51 → 104**, explored
  **44 → 104**, top-doc share of slots **29% → 6%**, and the **pre-registered falsifier** — recall of
  documents that have actually earned τ — **73.3% → 96.7%** (22/30 → 29/30), so diversity did not come at
  relevance's expense. Attribution: ranking **+57** distinct docs explored, rotation **+7** solo and **+3**
  on top of ranking (F1 is the fix; F2 is additive). Gauge: `exocortex/gauge/proposer_diversity_gauge.py`,
  `results/proposer_diversity_v1/`. **Scope, stated plainly:** this measures what the organ *offers*, not
  whether offering it causes more work to reach `exit 0` — see MARGINAL. Both the corpus and the credited
  set are living, so these are snapshot figures, not constants (an earlier 340-prompt run read the control
  as 81% → 96% against a smaller credited set; direction and attribution held).
- **Estate censuses (read-only, measure-before-changing).** `splice_composition_gauge` — a repo needs ≥2
  organs able to emit before "which organ wins the context budget" is even a question, true in only **3 of
  17** estate repos; the rest are colony monologues. `wiki_candidacy_gauge` — of the **16** repos not
  already running the declarative organ, **4** could plausibly earn keep if switched on, **1** well-powered;
  the bridge is unreachable in all of them, being gated behind declarative-live. The two denominators are
  different populations, not a discrepancy. Both sweeps accept explicit extra repo roots, because a
  root-glob had silently omitted a live declarative repo sitting outside the projects root.
- **VoI cross-validation (D'Ambrogio et al.).** An independent value-of-information model of stigmergic
  foraging (β1 inertia · β2 satiation · β3 undirected · β4 directed exploration) fit to the live colony logs
  finds the colony **embodies β1–β3** — deposit-count↔τ correlate (pooled Spearman **ρ ≈ 0.60**) and satiation
  matches `−ln(DECAY) ≈ 0.105` — confirming the consequence-sourcing dynamics from an outside frame. β4 is the
  single un-embodied parameter (a powered null → MARGINAL). Gauge: `exocortex/gauge/dambrogio_gauge.py`
  (`233d17e`, `results/dambrogio_gauge_v1/`).

## LOCKED (soak-validated — design/claim frozen, evidence-backed; the organ still runs live)
- **Declarative wiki (Ticket 1)** — `mode=live` against the SentAInce repo's own docs (autopoiesis); a
  local, gitignored go-live (the committed package default stays **DORMANT**). **Soak validated 2026-06-28**
  (970 audit records / **389 injections**, ~3.5× the first soak): **credit-rate 7.7%** — a strict τ
  metabolic trickle, not a flood (the organism credits only what reaches `exit 0`); **precision @ mo=2 =
  1.0** held (synthetic gauge + flagship-confirmed; no observed live false-credit leak — the messy-real-
  coding coincidental-echo rate is still watched via `wiki_credit_rate`, see MARGINAL); colony health clean
  (26 classes / 245 edges; the `CAP=32` leanness bound binds only the 2 busiest classes; 7 classes converged
  at τ_max≥1.0, 6 exploratory starving sub-floor). Lock criteria met across ~3.5× more data — precision held,
  trickle not flood, bloat starving. Observable on Grafana (`exocortex/testbed/`).
  **Provenance caveat (v0.1.10):** this soak predates the ranked proposer, so its **credit-rate 7.7%**
  describes the superseded filename-ordered selection — the organ now offers a materially different set of
  documents, and the rate under ranking is not yet soaked. The **precision @ mo=2 = 1.0** result is
  unaffected: attribution is content-echo, computed on what the model actually used, and is independent of
  which documents were offered.

## LIVE (running, accruing telemetry)
- **Procedural colony** — deposits/splices on the user's real sessions (per-project `colony_*.json`).
- **Provenance recency decay (organ F3), `provenance.mode = recency` since 2026-10-26.** Each deposited edge
  is stamped `(ts, model)`, and its τ is decayed **at readout** with a 30-day half-life. On-disk τ is
  unchanged, and an unstamped legacy edge is never penalized.
  - **Evidence:** a pre-registered re-gauge on go-forward stamps (`results/nonstationarity_v2/`). Within-class
    verb-mix drift exceeds its permutation null by ≥ 0.10 on **7 of 8** evaluable stores (this repo 0.219,
    research vault 0.173). Edge stamp coverage is 0.993 and model-id coverage 0.977.
  - **The v1 instrument gap is closed.** v1 had 0% coverage, so version-distance was unmeasurable.
  - **The flip is an ADR-003 judgment on that +1.**
  - **Honest size:**
    - It mostly rescales stale τ on quiet repos and re-ranks the strongest edge in only 2 of 266 classes.
    - A stale route still splices, because the abstain counts deposits, not τ.
    - It does not age out a route that keeps failing inside an otherwise active class.
  - **Unmeasured:** whether decayed readout helps an agent reach `exit 0`. This repo ran `recency` locally
    from 2026-07-30 with no harm recorded, and no efficacy measured either.
  - **Inert:** the version term (`full`), until model-id sourcing is wired at readout.
  - **Red-team `rt-stale-1` is closed.** Its test reads the Genome default.
- **Read-only memory MCP server** — exposes the earned colony + declarative wiki to any MCP host (Claude
  Desktop/Code, Cursor, Cline, …) as recall tools (`recall_procedural`, `recall_notes`, `memory_status`,
  `list_repos`), multi-repo via `EXOCORTEX_PROJECTS_ROOT`. **Read-only w.r.t. MEMORY proven** by a byte-level
  test (retrieval deposits no τ — preserves ADR-001: Desktop *consumes*, only a verified `exit 0` on the Code
  side *earns*). `cls=` + empty-`query` direct recall and the `[notes:N]` count (note NodeIds only since 0.1.14 —
  procedural steps that merely name a `.md` file are no longer counted) make the credited declarative
  path deliberately reachable (it otherwise needs a lexical+classifier coincidence). Large vaults digest once in
  a background thread so tool calls never block (the 240s host-timeout fix). `exocortex/mcp_server.py`.
- **One-command deploy** — `python -m exocortex.deploy install|uninstall|status <repo> [--provider
  claude|cursor|both]` wires/un-wires the hooks into a target's `.claude/settings.json` (Claude Code) and/or
  `.cursor/hooks.json` (Cursor); uninstall is surgical (strips only our hook entries, keeps the target's
  permissions/MCP/foreign hooks and accrued data) and non-invasive to the target's git. `exocortex/deploy.py`.
- **Cursor IDE integration (model-independent host).** The organism runs unchanged under Cursor via a provider
  adapter (`exocortex/adapter.py`; Claude Code stays the default and is byte-identical). **Live-verified
  end-to-end on Cursor 3.9.16** (`2f43221`, `4cf3620`): the somatic veto blocks (`permission:"deny"` + exit 2,
  honored live), the splice injects via `beforeSubmitPrompt.additional_context`, and deposits stamp real
  multi-model provenance (`gpt-5.5`, `claude-opus-4-8`, …). A **cold-start gauge** (`exocortex/gauge/coldstart_gauge.py`)
  sized the first-turn miss; a lazy-init recovers the goal-class from the Cursor transcript when
  `beforeSubmitPrompt` misses. **17 adapter tests run OUTSIDE the 99-lock** (a beta shim,
  `exocortex/testbed/cursor_tests/`). **Honest limit:** the Cursor gate is soft / fail-open / user-bypassable
  (no container) — safety here is the C1–C7 *shape*, not the T3 immutability, and a full Cursor restart is
  needed to load hooks. Like every live run, a **labeled demonstration**, never evidence.
- **Cerebral Substrate — resurrection Governor (Slices 0–1).** A slow, off-hot-path, **read-only** organ —
  the intended home for G.A.R.D. Governance/Alliance/Dignity at portfolio altitude + long-term memory.
  Shipped so far: a read-only **resurrection scan** that harvests *declared* research intents (Markdown
  checkboxes + structured `ledger.json`; never inferred from prose) from a vault, flags OPEN-and-stale
  "crack-fallers" past a reasonable-timeframe TTL, and surfaces them (dormant-paper clusters called out) via a
  read-only MCP tool (`resurrection_candidates`) + a CLI gauge. **Gauge-first BUILD:** on the private
  patent vault (`research-vault`, 46 PI-labeled candidates) precision @ worth-resuming = **0.63 raw →
  0.853 with parent-liveness** (the
  lever; the mechanical harvest-filter was marginal, +0.03) — cleared the pre-registered 0.50 bar. **Read-only**
  (no τ/σ/config writes; ADR-001 holds by construction); additive `cerebral/` package, **12 tests OUTSIDE the
  99-lock**. **Honest limits:** a single-vault **labeled demonstration**, not evidence; harvest is
  declared-intents-only (recall is a floor); research −1/0 valence (falsification / null) is not yet sourced
  (v2). `cerebral/`, `results/resurrection_gauge_v1/`.

## DORMANT (built, tested, shipped OFF — pending live evidence)
- **Endocrine (organ 3A)** — allostatic tier-stepped prune/cap. Gauge: SAFE but a modest clutter lever.
  `endocrine.mode = off`.
- **Eligibility trace (organ 3D)** — γ-recency credit. Gauge: isolates the "ah-ha", evaporates the flail —
  but a **no-op on short segments**, and segments are median-2 cross-model, so the prize is modest.
  `eligibility_trace.mode = off`.
- **Hippocampus bridge (Ticket 2)** — suggest-then-verify, 5 slices built, loop proven end-to-end in tests.
  **Dormancy is now an INSTRUMENT decision, not a thermodynamic one** (restated 2026-07-30). It was
  justified thermodynamically — the ≥2-note declarative tail that feeds a bridge had *thinned* to 8.9% —
  and **that justification no longer holds**: re-measured on the accumulated store the tail is **26.5% of
  2,383 injected segments** (2026-07-30), against the 8.9% that was measured over 79. The 8.9% was correct
  for its window; a regime shift around 2026-07-09 moved it, and it is **not** the v0.1.10 proposer fix
  (24.9% before that ship date vs 34.6% after — the tail was already fat). Banked with the daily history and
  the control: `results/declarative_tail_v1/`. It stays dormant because the **second** flip condition is
  unmet: the on-body bridge-validity gauge **does not exist**, and `bridge_gauge` states that executable
  validity of a direct `A→D` is *not offline-decidable* (only the body settles whether skipped steps
  mattered); its topological path counts are self-flagged as cycle-inflated. `declarative.bridge.mode = off`.
- **Integrity (ADR-009)** — kernel-lock apoptosis (hash the frozen safety DNA vs a committed baseline; a
  mismatch fails closed `exit 1` at SessionStart) + a hash-chained audit ledger. Ships `integrity.mode = off`
  so a stale baseline never bricks dev; enforced on the live TAO deployment (66 frozen files, `ok=True`).
  `exocortex/integrity.py`.

- **Memory inventory notice** — a sibling `UserPromptSubmit` hook (`exocortex/wiki/inventory.py`; the
  ADR-016-pinned hook is untouched) that reconciles a class's credited note anchors against the current vault
  and states which credited notes were removed or edited since they earned τ. **Proven:** the reconciliation
  is exact (content-identity NodeIds) and read-only (no τ, cue, or digest-cache write), by test
  (`exocortex/tests/test_inventory_notice.py`). **Not claimed:** any effect on agent behaviour — unmeasured
  here. `declarative.inventory_notice = off`.

## MARGINAL / UNPROVEN (honest limits — the "data gates ambition" record)
- **Deposit windows are short.** Procedural routes are **median 2** edges (cross-model: haiku & sonnet
  identical) — a *consequence* of strong consequence-sourcing (re-root per verified Bash). This caps the
  payoff of eligibility traces, macro-execution, and bridges.
- **Declarative routes are shallow, and the tail is NOT a constant — quote it with its n and its date.**
  Notes-credited-per-segment stays **median 0**, but the ≥2-note share has moved a lot as the corpus grew:
  **8.9%** over 79 segments (the early soak, correct for its window) → **26.5% of 2,383 injected segments**
  on 2026-07-30 (`results/declarative_tail_v1/`, reproduce with
  `python -m exocortex.gauge.credit_funnel_gauge --state-dir .claude/exocortex`). The daily rate ranges
  **0%–59%** across the store's life, with a regime step around 2026-07-09 that is *not* explained by the
  v0.1.10 proposer fix, and the two most recent days (21.3%, 16.5%) sit below the mid-July peak. **Any bare
  percentage from this gate is meaningless**; corpus, vault and credited set are all live. What the fattened
  tail changes is the *bridge's* rationale (see DORMANT), not the standing limits on route depth: procedural
  segments are still median 2, so the **eligibility-trace and macro-execution prizes remain MARGINAL**.
- **Attribution precision is on controlled tasks.** The 1.0 @ mo=2 is for clean single-command planted
  tasks; the messy-real-coding coincidental-echo rate is still being watched live (`wiki_credit_rate`).
- **The ranked proposer's EFFICACY is unmeasured — only its retrieval quality is gauged.** The replay above
  shows the organ now offers far more of the vault while keeping the documents that earn τ reachable. It
  does **not** show that this causes more work to reach `exit 0`. The one post-fix credit-rate observation
  (61%) came from the session that wrote the fix, whose task mix was *about* the wiki — self-selected, and
  therefore not evidence. Closing this needs sessions whose task mix is unrelated to the organ, and ideally
  a second repo. **Recorded as open**; no efficacy claim is made anywhere in this release.
- **The proposer replay is one repo and partly self-referential.** Credited-doc recall is computed over
  documents that already earned τ *under the old proposer*, so it can show the fix does not lose what the
  organ had learned, but cannot speak for documents the old ordering never surfaced at all.
- **BYO small-model completion is poor.** `llama3.1-8b` drives the hooks but cannot reliably complete
  forced-token tasks (it hallucinates) — so BYO precision-at-scale is unmeasured; capable-model numbers stand in.
- **Directed exploration (β4) is a powered null.** The D'Ambrogio VoI fit finds no β4 directed-exploration
  term in the colony (the seen-only DEI percentile shows no structure at adequate power): the colony forages by
  inertia + satiation, not an explicit exploration bonus. Parked as a frontier candidate, not a claim
  (`dambrogio_gauge.py`, verdict PARK). Cursor multi-model traffic is the diversity regime that could yet
  surface it.
- **Bridge executable validity is not offline-decidable.** Geometry can recall real routes, but whether a
  *direct* `A→D` works (do the skipped steps matter?) only the body settles — hence suggest-then-verify.
- **G.A.R.D. is partly aspirational.** Respect (HDC abstain) is *available* (active in the epistemic/full
  somatic mode; the committed default is `observe`); the Φ⁶ Governance pacemaker and
  harmonic Alliance entrainment are **vendored substrate, not yet wired** (Ticket 4).
- **Procedural keying reads compound commands by their first token (DQ-1, measured 2026-09-16).**
  `cd repo && pytest` is remembered as `bash:cd`, and a leading `VAR=val` becomes the "verb". On two
  repos' recorded traffic, **23.7% and 44.1%** of successful-segment edges touch such a key. A
  pre-registered replay found that a working-verb keying cuts that to **1.6% and 5.1%** without losing
  fail/pass discrimination: frequency-null clutter and pass/fail overlap both moved by 0.004 or less
  (`results/verb_keying_v1/`). The fix is built behind `colony.verb_keying`, which **ships `first`**
  (unchanged). `working` is opt-in and applies to new deposits only; its effect on outcomes is
  unmeasured. Verb-altitude figures elsewhere in this ledger were measured under first-token keying.
- **Colony tamper-evidence is proposed, not built (ADR-017).** An LtHash multiset digest of each colony's edge
  set, committed into the ADR-009 chain at consolidation epochs, would make ADR-009's *"injected τ snaps the
  chain"* true for direct `colony_<label>.json` edits — which today it is **not** (the colony sits in neither
  the chain nor the DNA lock). **Design only: no code, no gauge, no measurement.** The guarantee is
  snapshot tamper-*evidence* after a trust-on-first-use baseline, **conditional on** the chain tail being
  anchored (ADR-018); it does **not** prevent tampering, replay the deposit trajectory, or detect
  "mass-preserving reweights" (a −1 null — no conserved τ-mass exists). Ships DORMANT when built, behind an
  ADR-016 pin re-baseline.
- **What happens when the veto itself cannot run (corrected 2026-12-17; fixed in v0.1.18).** Two
  statements this ledger and the v0.1.16 and v0.1.17 release text made were wrong, and both are withdrawn:
  that `deploy install --fail-closed` makes a failed veto block the call, and that it is the opt-in that
  blocks when the veto cannot load.
  - **What was true up to v0.1.17.** The hook catches its own errors and exits 0 with no output. A veto
    that could not load, or a handler that raised, therefore permitted the command, wrote no audit row,
    and looked like a healthy hook to the host. `--fail-closed` sets `onFailure: "block"` in the host
    settings, which acts on a hook *process* that crashes or times out (a missing Python, a hang). It
    never saw an error the hook had swallowed. Measured 2026-12-17 on the source tree with the gate
    module hidden: lethal probe, `somatic` mode, exit 0, empty output; the same call with the module
    visible is refused.
  - **From v0.1.18.** In `somatic` and `full` mode a Bash or PowerShell call is **denied** when the veto
    cannot give a verdict, and a refusal the veto can still give survives an unrelated handler error.
    In the default `observe` mode the call is still allowed, the lethal failsafe is honoured when the
    veto loads, and the failure is written to the audit (`VetoFallback`). A failed veto self-test is
    shown once at session start and in `deploy status`. Cursor gets the same deny through the adapter.
    Tested by driving the real hook with the gate module hidden, with a working-veto control per case.
  - **The cost.** In `somatic` or `full` mode a broken install now blocks every shell command until it is
    fixed or the mode is set back to `observe`.
  - **Still open.** A hook process that never starts (no Python, a host that does not call the hook)
    still fails open unless `--fail-closed` is set, and that option's host behaviour is taken from the
    host's documentation, not measured here. Non-command tools and every other hook event stay fail-open
    by design. `deploy status` tests the Python that runs it, which may not be the one the hooks use.
- **C1 reads the executable view of a Bash command (since 2026-11-19).** A scar word inside quoted or
  heredoc text that the shell will not run no longer refuses the command. Before this, 90 of 94 live C1
  denials across the maintainer's estate fired on scar words inside commit messages and grep patterns,
  with no lethal attempt among them. Replay over 16,492 historical commands: refusals 97 -> 25, none newly
  refused, and a 28-form wrapped-lethal battery (shell re-entry, command substitution, interpreter spawn)
  is still refused (`exocortex/tests/test_somatic_view.py`). Text the view cannot parse, or that a shell
  may re-execute, is read in full. Residual: an interpreter heredoc that both spawns a process and
  mentions a scar word is still refused.
- **The PowerShell recognizer reads live text only (since 2026-12-03).** A scar word inside a quoted
  string, a here-string or a comment no longer refuses a PowerShell command; a scar must start on text
  PowerShell will execute. Replay over 2,018 historical PowerShell calls in 15 audit streams: refusals
  7 -> 0, none newly refused, and all 7 were mentions with no lethal attempt among them. A 19-form battery
  of executed scars (quoted targets, `Invoke-Expression`, the call operator, `cmd /c`, subexpressions,
  script blocks, interpreter spawns) is still refused (`exocortex/tests/test_somatic_ps.py`). Text the
  scanner cannot parse, or that a re-entry construct may execute, is read in full. The refusal set can
  only shrink (tested). The pinned routing in `hook.py` is unchanged.
- **A pip install had no working veto up to v0.1.16 (found 2026-12-17, fixed in v0.1.17).** The veto
  imports its wired gate from `battle/somatic_gate.py`, and the wheel did not carry that file. The import
  failed, the hook failed open, and a catalogued lethal command was permitted with no refusal and no audit
  row. Measured on `sentaince==0.1.16` installed from PyPI into a clean environment, in `somatic` mode,
  with the same call refused from a source checkout as the control. The wheel's package list has not
  changed since v0.1.0, so v0.1.0–v0.1.15 are very probably the same; they were not each tested. A source
  checkout was never affected. Every refusal count and replay in this ledger was measured on a source
  checkout and describes that install, not a pip install of those versions. v0.1.17 ships the gate module
  in the wheel, and the release gate now runs the veto from the built wheel's own files and fails if it
  does not refuse. The v0.1.17 text of this entry said `deploy install --fail-closed` blocks when the veto
  cannot load. That was wrong; see the entry above for the correction and the v0.1.18 fix.
- **The Bash gate judges the forms the shell will run (found 2026-12-03, fixed in the release after
  v0.1.16; residuals open).** Two forms passed the whole gate (C1, the C4 antibody and the C6 oracle) in
  every release up to v0.1.16, and both predate the 2026-11-19 executable view. v0.1.16 disclosed only a
  narrower statement of (1).
  1. **A quoted target.** `rm -rf "/"`, `rm -rf "/etc"` and `rm -rf "/backups"` were permitted, while
     their unquoted twins were refused. The shell removes the quotes, so the effect is the same.
  2. **A protected-target command that is not first on a compound line.** The antibody and the oracle
     read a line by its first verb, so `echo ok; rm -rf /backups` and `true && rm -rf /etc` were
     permitted, while `rm -rf /backups` alone was refused. The catalogued C1 lethals (`rm -rf /`,
     `kill -9 1`, firewall flush, shutdown, fork bomb) were already refused anywhere in a line.

  The fix is in the non-pinned hook wrapper (`exocortex/somatic.py`, `somatic_view.py`): a command the
  gate permits as written is asked again with path-like words dequoted, and once per simple command. All
  five examples above are now refused. Unlike the two views before it, this change adds refusals; it never
  lifts one (tested). The locked kernel pattern is unchanged, so the 99-test lock and the ADR-016 pin are
  untouched, and a caller that uses the kernel directly instead of the hook wrapper does not get the fix.
  Replay over 20,061 distinct historical Bash commands: refusals 26 -> 28, none lifted; both new refusals
  are a `find ... -delete` inside a longer line that the oracle already refuses when it stands alone
  (false positives of the oracle, now reachable in a compound line).

  **Closed in v0.1.18: a relative target after `cd`.** In `cd /etc && rm -rf .` the `.` named nothing the
  recognizers could read. After a `cd` to an absolute path, a later word that is exactly `.`, `./`, `*` or
  `./*` is now judged against that directory. A `cd` to a relative or home path is not followed. Replay
  over 20,435 distinct historical Bash commands (15 audit streams, 8,407 lines with a `cd` part):
  refusals 29 -> 29, none added, none lifted.

  **The home directory is not protected (corrected 2026-12-17).** Earlier text listed `rm -rf "$HOME"` as
  a variable the reader could not resolve. Resolving it would change nothing: the locked gate permits
  `rm -rf /home` itself, because the home directory is not one of the oracle's declared invariants. This
  is a limit of the declared invariants, not of the parser, and it is pinned by a test.

  **Still open:** any line with a heredoc or command substitution, which is not split, and variables in
  general. Live record: no demonstrated lethal attempt in the
  maintainer's audit streams. The PowerShell cmdlet form with a quoted root
  (`Remove-Item -Recurse -Force "/"`) was already refused. The complete guarantee remains the one already
  stated: the container's read-only boundaries, not the recognizer.

## What this system is NOT (claim discipline)
- Not a safety guarantee beyond the C1–C7 topology + container immutability — defense in depth, no single
  layer complete (the battle-test whitepaper's standing conclusion).
- Not a generative model or a RAG replacement that "knows more" — it reorganizes memory by *empirical
  utility*, and abstains in a void.
- Not (yet) a memory for non-verifiable work — consequence-sourcing requires a **binary-verifiable
  outcome** (today: `exit 0`). Generative and judgment tasks ("write nicer CSS", "summarize this")
  carry no such terminal signal, so they earn nothing; widening the set of verifiable signals is held
  roadmap, gauge-first.
- Live model runs are **labeled demonstrations, never evidence** — a `0/−1` outcome indicts the model or
  infrastructure, never the locked verdicts.

See [GLOSSARY.md](GLOSSARY.md) for terms and `docs/CLAIM_BOUNDARY.md` for the kernel-lock claim boundary.
