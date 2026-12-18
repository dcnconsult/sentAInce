# Changelog

What changed, and what it cost us to find out. Claims here must not exceed
[`docs/CLAIMS.md`](docs/CLAIMS.md) — the binding evidence ledger.

Numbers are measured on this project's own hardware unless stated, and negative results are kept.

## [Unreleased]

## [0.1.18] — 2026-12-17

**A correction and its fix.** The v0.1.17 notes said `deploy install --fail-closed` blocks when the veto
cannot load. It does not, and it never did. This release makes the hook itself refuse in that case, when
you have turned the veto on. The locked kernel is untouched: the 99-test C1–C7 lock passes as before and
there is no API change. The pinned hook gained 13 lines under a recorded re-baseline (ADR-016).

### Corrected

- **`--fail-closed` never covered a veto that cannot load.** The hook catches its own errors and exits 0
  with no output, so the host sees a healthy hook. `--fail-closed` sets `onFailure: "block"` in the host
  settings, which acts on a hook process that crashes or times out. Measured on the source tree with the
  gate module hidden: lethal probe, `somatic` mode, exit 0, empty output, no audit row; refused with the
  module visible. The v0.1.16 line "makes a crashed veto hook block the call" was too broad for the same
  reason. `docs/CLAIMS.md` carries the correction.
- **The home directory is not protected.** v0.1.17 listed `rm -rf "$HOME"` as a variable the reader could
  not resolve. Resolving it would change nothing: the locked gate permits `rm -rf /home` itself, because
  home is not one of the oracle's declared invariants.

### Fixed

- **A veto that cannot run now refuses, when you turned it on.** In `somatic` and `full` mode a Bash or
  PowerShell call is denied when the veto cannot give a verdict, with a reason that says so. A refusal
  the veto can still give survives an unrelated error in the handler.
  - In the default `observe` mode the call is still allowed. The failure is now written to the audit
    (`VetoFallback`), and the lethal failsafe is honoured whenever the veto loads.
  - Cursor gets the same deny through the adapter.
  - **Cost:** in `somatic` or `full` mode a broken install blocks every shell command until it is fixed
    or the mode is set back to `observe`.
  - Tested by driving the real hook with the gate module hidden, with a working-veto control per case.
- **A broken veto is visible.** The session-start line carries a warning when the veto self-test fails,
  `deploy status` reports `veto: {ok, detail}`, and `deploy install` warns. A working veto stays silent.
- **A relative target after `cd` is judged against that directory.** `cd /etc && rm -rf .` passed the
  gate up to v0.1.17 and is now refused. Only a `cd` to an absolute path is followed.
  - Replay over 20,435 distinct historical Bash commands (8,407 with a `cd` part): refusals 29 -> 29,
    none added, none lifted.

### Still open

- A hook process that never starts still fails open unless `--fail-closed` is set. That option's host
  behaviour is taken from the host's documentation, not measured here.
- Lines with a heredoc or command substitution are not split, and variables are not resolved.
- Non-command tools and every other hook event stay fail-open by design.

## [0.1.17] — 2026-12-17

**If you installed with `pip`, upgrade.** Up to v0.1.16 a pip install had no working safety veto. This
release fixes that, closes the two Bash gate gaps found while testing v0.1.16, and changes the license.
The locked kernel is untouched: the 99-test C1–C7 lock passes as before, the pinned hook is
byte-identical, and there is no API change.

### Fixed

- **The veto now works from a pip install.** The veto imports its wired gate from
  `battle/somatic_gate.py`, and the wheel did not carry that file. The import failed and the hook failed
  open, so a catalogued lethal command was permitted with no refusal and no audit row.
  - Measured on `sentaince==0.1.16` from PyPI in a clean environment, with a source checkout as the
    control (refused there). v0.1.0–v0.1.15 share the same package list and are very probably the same;
    they were not each tested. Source checkouts were never affected.
  - The wheel now ships the gate module. The release gate runs the veto from the built wheel's own files
    and fails if it does not refuse, with a control that the check fails when the module is missing.
  - Still open at this release: a veto that cannot load fails open silently. (This entry first said
    `deploy install --fail-closed` blocks instead. That was wrong; corrected and fixed in 0.1.18.)
- **The Bash gate judges what the shell will run: quoted targets and each command of a compound line.**
  Up to v0.1.16 two forms passed the whole gate: a quoted protected target (`rm -rf "/"`,
  `rm -rf "/etc"`), and a protected-target command that was not first on a compound line
  (`echo ok; rm -rf /backups`). v0.1.16 disclosed only the quoted-root case. Both are now refused.
  - The fix is in the non-pinned hook wrapper. The locked kernel, the 99-test lock and the ADR-016 pin
    are untouched. This change adds refusals and never lifts one (tested).
  - Replay over 20,061 distinct historical Bash commands: refusals 26 -> 28, none lifted. Both new
    refusals are a `find ... -delete` inside a longer line, which the oracle already refuses alone.
  - **Still open:** variable targets (`"$HOME"`), a relative delete after `cd`, and lines with a heredoc
    or command substitution. See `docs/CLAIMS.md`.

### Changed

- **License: Apache-2.0 -> BSD 3-Clause Clear** (SPDX `BSD-3-Clause-Clear`), from this release on. The new
  license grants copyright permissions and states that no patent license is granted. Releases v0.1.0
  through v0.1.16 were published under Apache-2.0 and stay available under it. Recorded as ADR-026, which
  supersedes the license clause of ADR-011. `pyproject.toml` now declares the license, so PyPI shows it.

## [0.1.16] — 2026-12-03

This release makes the safety gate stop refusing commands that only **mention** a dangerous word. It came
from a census of the gate's own refusals: 90 of 94 live Bash denials, and all 7 PowerShell denials, were a
word inside a commit message, a search pattern or a comment. None was a lethal attempt.

The locked kernel is untouched: the 99-test C1–C7 lock passes as before and there is no API change. In both
shells the refusal set can only shrink, and that is tested. The pinned hook changed by 7 lines (harness
turns, below) under a recorded ADR-016 re-baseline. **One gap in the kernel pattern is disclosed below and
is not fixed in this release.**

### Fixed

- **Bash: C1 reads the executable view of a command.** Text inside quotes or a heredoc that the shell will
  not run no longer refuses the command (`git commit -m "halt the retry loop"` now passes).
  - Replay over 16,492 historical commands: refusals 97 -> 25, none newly refused.
  - A 28-form battery of wrapped lethals (shell re-entry, command substitution, interpreter spawn) is still
    refused. Text the view cannot parse, or that a shell may re-execute, is read in full.
- **PowerShell: the recognizer reads live text only.** A scar word inside a quoted string, a here-string or
  a comment no longer refuses the command.
  - Replay over 2,018 historical PowerShell calls: refusals 7 -> 0, none newly refused.
  - A 19-form battery of executed scars (quoted targets, `Invoke-Expression`, the call operator, `cmd /c`,
    subexpressions, script blocks) is still refused.
- **Harness-started turns are no longer treated as goals.** Claude Code fires the prompt hook for task
  notifications and subagent hand-backs. Such a turn now keeps the session's class, trail and attribution,
  splices nothing, and is audited as `reason=harness-turn`. Before this, one notification-shaped class
  was 193 of 342 prompt rows in one repository over seven weeks.

### Known gap (disclosed, open)

- **C1 does not recognise a quoted root target.** `rm -rf "/"` and `rm -rf '/'` classify BENIGN; the
  unquoted forms are refused. The gap predates this release and sits in the locked kernel pattern, so the
  fix needs a recorded re-baseline and will ship separately. No lethal attempt appears in the maintainer's
  audit record. See `docs/CLAIMS.md`.

### Added

- **`deploy install --fail-closed`** (Claude Code >= 2.1.295) sets `onFailure: "block"` on the veto hook, so
  a crashed or timed-out hook blocks the tool call. It is off by default, because a broken hook would then
  block every tool call. The fail-open default is disclosed in `docs/CLAIMS.md`.
- **A disposable trial container for the A4 efficacy study** (`docker/Dockerfile.a4trial`) and the study's
  harness (`exocortex/efficacy/`). The pre-registration (`results/efficacy_a4_v1/PREREG.md`) is a **draft**:
  nothing is frozen and no trial has been scored.

## [0.1.15] — 2026-11-14

This release makes the memory readout **age-aware by default**, makes cross-repository orientation work
for repositories that live anywhere on disk, and makes the metrics exporter fast again. The default change
rests on a pre-registered re-gauge, published under `results/` with its frozen protocol.

The kernel is untouched: the 99-test C1–C7 lock passes as before, there is no API change, and the
ADR-016-pinned control plane (`hook.py`, `colony.py`, `epistemic.py`) is byte-identical. **One default
changes** (recency decay, below), with a one-line opt-out that restores the previous readout exactly.

### Changed

- **Recency decay now ships on (`provenance.mode = recency`).**
  - **Why:** a pre-registered re-gauge (`results/nonstationarity_v2/`) found within-class route drift above
    its permutation null on 7 of 8 repos, with 99% of edges now timestamped.
  - **What changes:** a route that is never reconfirmed reads at a decayed weight, with a 30-day half-life.
    In practice this mostly lowers the weight shown for stale routes on quiet repos, and it changes which
    route ranks first in about 1% of classes. A stale route is still offered.
  - **Not claimed:** whether this helps an agent succeed is unmeasured.
  - **Opt out:** `provenance.mode = off` restores the raw readout byte-identically.
  - Red-team gap `rt-stale-1` closes, leaving 8 open.

### Added

- **The recall skill that `deploy install` writes now explains the readout it sees.** It covers
  recency-decayed weights (a low weight means "not reconfirmed lately", not "known wrong"), the
  "Contested" line, and the inventory notice. An existing deployment picks this up on its next
  `python -m exocortex.deploy install`; the skill is only ever overwritten when it carries our marker.
- **Consumer contract tests** (`exocortex/tests/test_consumer_contracts.py`). They pin the audit, colony,
  keying, exporter and plugin surfaces that downstream tools depend on, so an incompatible change fails here
  first.
- **Three new read-only gauges**, each with its pre-registration and banked result:
  `exocortex/gauge/masked_exit_gauge.py`, `failing_splice_gauge.py` and `read_time_validity_gauge.py`. Run
  them on your own stores to see how your memory behaves (see *Measured* below for what ours showed).

### Fixed

- **Orientation finds repositories outside the projects root** (`exocortex/orient.py`). The estate view, the
  `orient_repo` MCP tool and the CLI each guessed `<projects_root>/<name>`, so a repository that lives
  elsewhere was never really read. One resolver now checks that path first and then the repo registry the
  exporter already uses (`~/.exocortex/repos.json`, or `EXOCORTEX_REPO_REGISTRY`). A name with no known
  root is never invented.
- **Orientation no longer reports "no tests found" on large repositories.** The probe only saw tests in
  directories its bounded file walk reached. Test presence is now checked directly at the root and one
  package level down, independent of that cap.
- **A capsule's declared status now outranks README prose** when orientation grades a repository, and a
  capsule may declare its own activity.
- **The exporter's `/metrics` no longer recomputes the gauge board on every scrape.** The gauges are
  slow-moving statistics and are now memoized for 300 s. Measured on the maintainer's 17-repo estate
  (2026-10-12): one render took 7.3 s before; after, 2.67 s cold and 0.31 s warm. Cached values carry their
  age in `exocortex_gauge_board_age_seconds` and are never presented as computed this scrape.
  `EXOCORTEX_EXPORTER_GAUGE_TTL_S=0` restores per-scrape computation. Per-repo metrics stay live.

### Measured

Three candidate mechanisms were gauged under frozen pre-registrations and are parked on their results:

- *Credit-withholding for silenced, exit-masked commands* (`results/masked_exit_v1/`). The cost was small,
  under 1% of deposits, but on one of two repos such commands were retried *less* often than comparable
  ones, so the rule's own decision criterion was not met. The red-team gap stays pinned.
- *A "failing" marker for a suggested route* (`results/failing_splice_v1/`). Suggested routes fail rarely
  (6–7% of followed turns), like the same commands do elsewhere, and are never re-suggested unchanged.
- *A read-time check of the files a served memory cites* (`results/read_time_validity_v1/`). Nothing served
  cites a file that no longer exists, because the measured repositories almost never delete or rename
  files. Parked until a repository with real file churn shows the need.

## [0.1.14] — 2026-10-12

This release is about **what the agent is told about its own memory**. `memory_status` reports how many
verified notes a task class has earned (`[notes:N]`). An audit of that count against real stores found it
counting a few of the wrong things. Building a check that compares the count against what the agent actually
received turned up a second id-shape mismatch, which is fixed in the same change.

The kernel is untouched: the 99-test C1–C7 lock passes as before, there is no API change, and the
ADR-016-pinned control plane (`hook.py`, `colony.py`, `epistemic.py`) is byte-identical. The new hook ships
dormant. Safe upgrade.

### Fixed

- **`[notes:N]` counted procedural steps as notes.** The rule was "any node id containing `.md`". A census of
  the maintainer's stores (2026-10-12) found **5 of 349** such ids were *shell steps* whose argument named a
  Markdown file (`bash:README.md`), not notes. The count and
  `recall_notes` now accept only note NodeIds as the digest mints them (`{path}.md#{hash}`, plus the `~n`
  suffix for duplicate blocks), via one rule in `exocortex/wiki/digest.py`. The regression tests fail
  against the old rule. The research gauges keep their original rule so that banked results stay
  reproducible.

### Added

- **Memory inventory notice** (`exocortex/wiki/inventory.py`, **dormant**). This is a second, *sibling*
  `UserPromptSubmit` hook; the pinned main hook is unchanged. It compares the notes a task class has earned
  against the current vault, and tells the agent when credited memory is missing or stale. For example:
  *"Only 3 of 4 are present: 1 removed from the vault (…). Memory for this task is incomplete or outdated —
  verify the affected conventions against the code before relying on it."*
  - **Exact, not heuristic:** note ids are content-identity, so a changed hash is a changed note.
  - **Read-only:** it writes no τ, no cue, and not the digest cache. All three are pinned by test.
  - **Enable:** set `declarative.inventory_notice` to `gap` (or `always`), then register
    `python -m exocortex.wiki.inventory UserPromptSubmit --state <repo>/.claude/exocortex` after the main
    hook (see `exocortex/docs/USERS_GUIDE.md`).
  - **Not claimed:** whether the notice changes what an agent does. That is unmeasured here.

### Docs

- **ADR-025 — Judgment Port (PROPOSED).** This is a doctrine and an interface contract for fast
  typed-judgment models. Such a model may inform a human decision but never make one. It may never write τ,
  grant credit, or allow or deny a command. Backends default to local, and a failure falls back to the
  status quo. No judgment is shown without this estate's own measured calibration. The ADR builds nothing
  and names no vendor. Its first measurement is a pre-registered offline shadow replay.

## [0.1.13] — 2026-09-16

A red-team pass over the memory itself drove this release: eight attack families driven through the real
hook, each attack run against the code before any test was written, and every gap pinned as a strict
xfail rather than hidden. A read-only replay of two repos' recorded audits then sized what to fix first.
The largest finding was not an attack: it was how compound commands are keyed. Every fix below was
replayed or pre-registered before it landed.

Nothing touches the kernel. The 99-test C1–C7 lock is untouched and there is no API change. Two
control-plane edits were admitted under ADR-016 with recorded re-baselines (`980f4cf`, `8435d6c`). Every
behavior change is either opt-in or can only withhold a memory deposit, never add one. Safe upgrade.

### Added

- **Memory red-team suite** (`exocortex/tests/redteam/`, 41 passing + 9 strict-xfail).
  - **Attack families:** prompt injection, forged stores, misleading tool output, stale state, conflict,
    revocation, cross-project transfer, route keying.
  - **What passes pins what holds:** text-only attacks earn no τ; the audit-edit control is detected;
    memory never crosses project state directories.
  - **What xfails pins what is open**, including:
    - a hand-edited colony store is not detected (ADR-017 is designed, not built);
    - a trivially-succeeding final command credits the whole trail;
    - recency decay ships dormant;
    - there is no targeted revoke for a route.
- **`colony.verb_keying`**: `first` (default, unchanged) or `working` (opt-in; new deposits only).
  - **The problem:** the shipped keying files `cd repo && pytest` as `bash:cd`, and `VAR=1 python x.py`
    as `bash:VAR=1`.
  - **The evidence:** the pre-registration (`results/verb_keying_v1/PREREG.md`) was frozen before the
    gauge existed. The replay over two repos' traffic was +1: navigation/env-keyed edges fell 23.7% →
    1.6% and 44.1% → 5.1%, while frequency-null clutter and pass/fail overlap moved by ≤ 0.004.
  - **Scope:** the result shows no *loss* of discrimination, not a gain. Whether the keying helps an
    agent reach `exit 0` is unmeasured. Gauge: `exocortex/gauge/verb_keying_gauge.py`.
- **A "contested" line in recalled procedural memory** when alternatives out of one step are within 10%
  of the strongest. It is read-side only (no τ change). About 12–15% of served classes on two live stores
  gain one line.

### Fixed

- **Masked failures read as success.** When an agent masks a command's exit code (`|| true`,
  `; echo "exit: $?"`), the hook judges the outcome from stdout/stderr.
  - **Newly recognized:** lowercase `exit code N`, `exit status N`, pytest `N failed,` summaries,
    `npm ERR!`, `make: ***`, line-start `error:`, `Permission denied` (except on `warning:` lines) and
    bare exception lines.
  - **Replay before shipping:** over 6,671 recorded successes, 0.52% / 0.32% now read as failures, and
    every inspectable flip was genuine failure output (`results/outcome_signatures_v1/`). Two rules were
    tightened after a first replay showed benign flips. A false positive only withholds τ.
  - **Still open:** a command that also silences its output leaves nothing to read.
- **The MCP pre-warm cache poisoner** (on the record since 0.1.12). The server now carries the target
  repo's `declarative.exclude` on every digest and never writes the hook-owned `wiki_cache.json`; server
  misses persist to `wiki_cache.server.json`. Poisoned caches self-heal on the hook's next re-digest.

### Docs

- **ROADMAP §2b** lists the memory-integrity gap families and the measured gate that closes each.
- **CLAIMS** records the keying defect (DQ-1) with its banked numbers, and the test counts are refreshed:
  509 organism (+9 strict-xfail red-team gaps) / 49 battle / 37 cerebral / 120 tuner, plus the untouched
  99-lock.
- **ADR-016** carries both re-baseline records.

## [0.1.12] — 2026-09-01

Two instruments drove this release, and both found something real. A live-session post-mortem
root-caused why one MCP memory call could freeze the whole memory server for half an hour. And an
edge-count anomaly in the reflection layer traced back to the organism having silently stopped
sleeping: consolidation's only trigger was context compaction, and big context windows made
compaction extinct. Both fixes ship here, each with the measurement that found it and the
regression pin that keeps it closed.

Nothing touches the kernel: the 99-test C1–C7 lock is untouched, there is no API change, and the
declarative organ still ships **dormant**. Safe upgrade.

### Fixed

- **The MCP stdio server could wedge for 30 minutes on one `memory_status` call.** Root-caused from
  a live session (2026-08-09): a `git` spawned by the server **inherits the server's stdin** — the
  JSON-RPC pipe, which always carries a standing blocking read. Git-for-Windows' startup probe parks
  in the kernel behind that read; the timeout kills only the shim while the grandchild survives
  holding the output pipes, and the post-kill join then blocks forever **on the event loop** — so one
  stuck call froze the entire server, background vault-warming wedged identically, and every server
  start leaked unkillable `git` zombies. Fix: `stdin=DEVNULL` at every MCP-reachable spawn
  (`exocortex/wiki/store.py`, `cerebral/intents.py`). Verified by A/B control — inherit-stdin hangs
  to timeout, DEVNULL completes in 0.02 s — and pinned by an AST scan that fails any new subprocess
  call in those modules without an explicit stdin.

### Added

- **Wall-clock circadian sleep.** Memory consolidation (decay, prune, cap) fired only on context
  compaction — and compaction went extinct under large context windows: zero compaction events in
  39/40 transcripts after 2026-07-21, 30 days without a single consolidation, 48/175 stores never
  consolidated, raw edge growth distorting every edge-count consumer downstream. SessionStart now
  runs the sweep when the newest consolidation stamp is older than 24 h (the cadence sleep actually
  lived under in compaction's era). Fail-open — sleep can never break a session start — and
  idempotent under racing triggers (a min-age re-check under each store's lock). ADR-001 holds: this
  changes *when* the existing decay pass runs, never what earns memory. **First wake verified live
  2026-08-26: 177/177 stores consolidated and stamped, coverage 1.0** — banked at
  `results/circadian_wake_v1/`.
- **Agent-identity audit dimension.** Subagents run under the parent's session id, so concurrent
  subagents were indistinguishable in the audit stream. Every audit row now carries
  `agent_id`/`agent_type`, threaded from hook stdin at all 7 call sites — always written, never
  omitted, so the era stays readable from the row alone (absent = pre-dimension, `""` = main loop,
  value = subagent). Chain-safe by construction; mixed-era chains verify green. Instrumentation
  only: no gate or metric consumes it yet.

### Docs

- **A known defect is on the record before its fix:** the MCP server's startup pre-warm can rewrite
  a repo's derived `wiki_cache.json` with the wrong inclusion boundary (`docs/ROADMAP.md` §MCP). The
  cache is derived state, not memory — no τ is affected — and the fix is queued.
- `docs/CLAIMS.md` test counts refreshed against the real suites: 444 organism / 49 battle /
  37 cerebral / 120 tuner, plus the untouched 99-lock.

## [0.1.11] — 2026-08-04

This release closes a loop the project was built to close: the governance RFC drew its first external
falsification — an autonomous agent operator pressure-testing whether the audit chain's tail anchor is
itself re-verified from outside the writing path — and auditing the claim against our own ledger found
the public governance mapping had over-claimed. The correction, the acceptance criterion that came with
it, the instrumentation the same failure class demanded elsewhere, and a re-measurement that retires the
bridge's old dormancy reason ship together here.

Nothing touches the kernel or the ADR-016 P1-pinned control plane. The declarative organ ships
**dormant** as before; the one behavioural change on a live declarative deployment is an *additional*
audit record class.

### Fixed

- **The governance mapping over-claimed two proposed mechanisms as shipped.** `docs/GOVERNANCE.md`
  bundled ADR-018 (strict tail anchor + checkpointing) and ADR-017 (colony LtHash digest) — both
  PROPOSED and unbuilt — into table rows tagged **SHIPPED**, riding their shipped neighbors (the ADR-009
  chain, the ADR-016 pin). `docs/CLAIMS.md` was honest throughout; the mapping exceeded the binding
  ledger. Found via the first external falsification on the governance RFC
  ([Discussion #9](https://github.com/dcnconsult/sentAInce/discussions/9)); the rows now split shipped
  from proposed and state the honest verification scope — reader-triggered, with tail truncation
  undetected until ADR-018 builds. Credited in ADR-018's design record, which also adopts the reporter's
  criterion as an acceptance condition: an anchor is admissible only when its re-verification is
  recurring and runs outside the writing process's control.
- **A torn audit row no longer poisons a gauge read.** `credit_funnel_gauge` could return the parked
  verdict on a mid-write row; it now skips the torn row and says so.
- **The community roadmap carried a superseded number as a live reason.** It still gave the 8.9% ≥2-note
  tail as why the bridge stays dormant; re-measurement retired that reason (see Added) and the roadmap
  now states the real remaining blocker.

### Added

- **The ingest boundary's fail-open is now audited.** `ingest: "tracked"` falls open to `all` by
  contract (ADR-007) when git cannot resolve inside the hook process — previously with no trace. The
  live hook path now stamps a `WikiIngestFailOpen` audit record carrying `requested`/`resolved`/
  `reason`. Read-only consumers (gauges, the MCP server) deliberately do not stamp — measuring a repo
  must never write to it. `declarative.exclude` is documented as the companion seatbelt bounding what a
  fall-open can digest (keep it under `idf_max_nodes` or IDF ranking silently degrades to uniform).
  Knob table rows for `ingest` and `exclude` added to `docs/OPERATIONS.md` — both existed, neither was
  documented.
- **The bridge-validity gauge** (`exocortex/gauge/bridge_validity_gauge.py`) — the on-body gate for the
  dormant hippocampus bridge. Offline geometry was never the open question; whether a proposed `A→D`
  shortcut is *executably valid* is, and only the body can answer it. This gauge is now the bridge's
  single flip condition.
- **The declarative tail, re-measured and banked** (`results/declarative_tail_v1/`): the ≥2-note tail
  read **8.9% over 79 segments** in the early soak and reads **26.5% of 2,383 injected segments** on
  2026-07-30. Both figures are correct for their windows — the store is living, so every percentage is a
  dated snapshot, never a constant. Consequence: the bridge's thermodynamic dormancy reason is retired;
  the validity gate above is the honest one left.
- **ADR-024 — conditional essentiality**, and the seventh organ-contract field (`regime_frequency`):
  judge an organ in its regime, at that regime's measured rate, not on global averages.
- **`release/tag_drift_sweep.py`** — an advisory pre-release sweep for the drift class this release
  fixed: an unbuilt ADR riding a bundled row's shipped tag. Exit-1-on-hit; deliberately not a ninth gate
  unless promoted on the record.

### Docs

- `docs/LANDSCAPE.md` re-reviewed (2026-08-04): the audit bullet now carries the honest scope the #9
  exchange forced, linking the thread — corrections landing on the record is the page's own contract.
- `docs/CLAIMS.md` exocortex suite count corrected 413 → 435.
- A standalone direction post for prospective collaborators:
  [Discussion #33](https://github.com/dcnconsult/sentAInce/discussions/33).

## [0.1.10] — 2026-07-25

This release comes out of a measurement pass over the declarative organ: a log audit across the live
stores, three purpose-built censuses of the estate, and a replay of this repo's own prompt history through
both the old and new selection paths. The audit showed the organ spending 12–14 KB of context per turn on
tissue it was selecting in **filename order** rather than by relevance. Ranking it, rotating the
exploration channel, and giving the ingest boundary an exclusion list are what that measurement produced.

Nothing here touches the kernel or the ADR-016 P1-pinned control plane (`hook.py` / `colony.py` /
`epistemic.py` are byte-identical). The declarative organ ships **dormant** as before, so a default
install sees no behavioural change beyond a read-path fix and cleaner ingestion.

### Fixed

- **The wiki proposer now ranks by relevance rather than filename.** `propose._lexical` matched on any
  single shared token and returned nodes in vault **file order**; `proposer_k` then truncated, so the cap
  was doing the selecting and `.claude/` sorts first. Measured on the live 3,980-node vault:
  *"fix the failing test in the colony deposit path"* produced **2,313 matches (58% of the vault)**, the
  24 kept were all skill files, and none concerned the colony. Across 33 live sessions **18 distinct
  documents (9.5% of 189)** were ever injected. Proposals are now ranked by IDF-weighted surface overlap
  before the cap (`declarative.lexical_rank`; `idf_max_nodes` bounds the O(N)-per-hook IDF pass —
  ~28 ms/4k nodes, so a 194k-node vault degrades to uniform weights rather than paying ~1.4 s a turn).
- **The exploration channel now rotates.** `splice._select` admitted the first `explore_budget` sub-floor
  notes in that same fixed order with no memory, so the same never-credited notes were re-offered each
  turn (`exocortex-reflection/SKILL.md`: 109 blocks offered, 5 ever credited). Admission is now
  least-offered-first from `wiki_offers.json` (`declarative.explore_rotate`). This is not a σ scar —
  nothing is banned, an exhausted pool still explores, and a note's count clears when it earns τ.
- **Rendering a splice no longer mutates state.** `splice_payload` delegates to `splice_with_ids`, so the
  new offer ledger was writing from the read-only MCP path, and the test suite wrote into the repo's own
  live store. A pre-existing test caught it; fixed with `record_offers=False`.
- **Six documentation disclosures brought current**: several docs still described the `semantic`
  cue-classifier as the genome default after it moved to `lexical` (issue #4). `docs/FEATURES.md` also
  carried a superseded **18%** ≥2-note tail where `CLAIMS.md` binds **8.9%** — a document standing above
  the ledger, which is the direction we most want to catch. Organism test count in `CLAIMS.md` refreshed
  370 → **412**.

### Added

- **`declarative.exclude`** — vault-relative globs the organ must not ingest, applied under either ingest
  boundary and **pruned from the walk** rather than filtered after it. Motivated by measurement: a frozen
  `results/*/ab_snap/*` snapshot was **42% of this repo's vault** and had accrued **11 τ edges belonging
  to the live `docs/ADR.md`** — a duplicate corpus competes with the original for credit. Filtering after
  `rglob` bought **0 ms**, because discovery (51 of 67 ms), not the cache parse, was the dominant term;
  the pruning walk took **`load_graph` 76 → 24.7 ms** and discovery 54.7 → 11.1 ms, on every prompt and
  every consequence. Build directories (`.git`, `node_modules`, `__pycache__`, `.pytest_cache`, …) are
  always pruned — `.pytest_cache/README.md` had been digesting as declarative memory. Ships empty (ADR-003).
- **Three read-only gauges.** `splice_composition_gauge` (organ contention ceiling — ≥2 organs can speak
  in only **3 of 17** estate repos); `wiki_candidacy_gauge` (could the organ earn keep if flipped on here —
  **4 of 16** qualify, one well-powered; the bridge is unreachable everywhere, being gated behind
  declarative-live); `proposer_diversity_gauge` (the before/after gate below). The two denominators are
  different populations, not a discrepancy: contention is surveyed across all **17** estate repos, while
  candidacy asks which of the **16** *not already running the organ* could earn keep by flipping it on.
  All sweeps take explicit extra repo roots, because the estate's largest vault lives outside the projects
  root and a root-glob had silently omitted a **live** declarative repo from the first census.

### Measured

- **The gate** — banked at [`results/proposer_diversity_v1/`](results/proposer_diversity_v1/RESULTS.md).
  A write-free replay of this repo's real prompt history (**344 prompts**, 2,305-node vault, 105 distinct
  documents) through both selection paths: distinct docs proposed **51 → 104** of 105, explored
  **44 → 104**, top-doc share of slots **29% → 6%**, and the pre-registered falsifier — recall of docs that
  have actually earned τ — **73% → 97%** (22/30 → 29/30). Diversity did not cost relevance. Attribution
  across four arms: ranking **+57** distinct docs explored, rotation **+7** alone and **+3** on top of
  ranking, so F1 is the fix and F2 is additive. This is a **retrieval-quality** result, not an outcome
  claim — it measures what gets offered, not what reaches `exit 0`. Both the corpus and the credited-doc
  set are living, so these are snapshot figures, not constants: an earlier 340-prompt run read the control
  as 81% → 96% against a smaller credited set. Direction and attribution have held across runs.
- **The estate's largest vault runs the declarative organ live at 194,502 nodes / 118.5 MB** — ~19× the working
  hot-path ceiling, ≥0.53 s of pure JSON parse per graph-loading hook. Reported, not changed.

### Documented

- **ADR-023 — dreaming: ±1-gated generative reflection at sleep** joins the public decision log. The
  implementation is a commercial leaf and is not in this tree; the ADR is published because the decision
  record is public even when the code is not (the ADR-011/012 pattern). Worth reading for one property:
  a dream is a *reflection*, never a τ writer, and it runs as a sibling `PreCompact` hook so the ADR-016
  control-plane pin is untouched. Its efficacy is a later gauge, not an assumption.

### Not done, deliberately

- Switching this repo to `ingest: "tracked"` is 2.7× faster to discover but drops 6 untracked files
  including two skills carrying **30 earned τ edges**. Speed is not worth orphaning memory.
- No efficacy claim for the ranked proposer. The replay measures retrieval quality; whether better offers
  cause more work to reach `exit 0` needs sessions whose task mix is not about the wiki, and a second repo.

## [0.1.9] — 2026-07-22

The safety floor stops being Bash-only, the organism learns to report its own dose, and three claims
we had been making get withdrawn by our own re-analysis. **The kernel is untouched** — 99 frozen tests,
C1–C7 lock, no API change. The one behavioral change is a gate that refuses *more*, never less.

### Added

- **🛡️ The somatic veto now covers PowerShell (ADR-021).** An audit of **16,623 live records across 10
  repos** found the gate evaluating Bash 3,362/3,362 and **every other tool 0** — including **828
  PowerShell calls**. On a Windows host PowerShell *is* the shell, so the refusal floor that is this
  product's whole thesis did not cover the platform's primary command channel. It does now, under the
  same mode semantics as Bash: cmdlet forms, alias forms (`ri`/`spps`/`del`), parameter abbreviations,
  and `-EncodedCommand` payloads unwrapped before matching. Coverage of *mutating* tool calls rises
  **46% → 57%**. That is a coverage number, not a harm-prevention claim: it says the channel is no
  longer dark, nothing more. The change can only ever turn an `allow` into a `deny`.
  **The residual is disclosed, not closed** — splatting, variable indirection (`& $cmd`), and
  `Invoke-Expression` over computed strings are unrecognizable to *any* static vocabulary.
- **📊 `sentaince status --full` — the self-evidencing usage report.** The organism's one visible event
  is a refusal, which fires roughly once per thousand tool calls, so a working install and a broken one
  look identical from the outside (the 0.1.5 DOA arc is that scar). This answers the question the vitals
  line doesn't: *is it doing anything for me, and how much?* Two numbers — **memory contribution** (share
  of prompts where an earned route existed to splice) and **somatic coverage** (share of mutating tool
  calls the floor actually evaluated). Read-only, stdlib-only, reads your own repo's audit log; nothing
  is written and no telemetry exists. **It reports dose, never effect**, and the footer says so.
- **📁 File writes are formally out of the somatic floor's scope (ADR-022).** Write/Edit are 3,074 of the
  ungated calls, and the honest reason they stay ungated is that a write has no *shape* to recognize —
  the same call is a fix or a wipe depending on content the gate cannot judge. Recorded as a **negative
  decision** so "Write/Edit are ungated" stops reading as an open gap forever.

### Corrected

- **We re-analyzed our own A/B result and lost the secondaries.** The guide-accrue A/B's headline stands
  — paired ON/OFF, 50/80 vs 38/80, **p = 0.0781 against a pre-registered gate of p ≤ 0.05 that remains
  openly unmet** — but a re-analysis holding the *secondary* measures to the same paired test as the
  primary found that none of them survive it:
  - The **"cleaner on out-of-scope writes" claim is withdrawn.** Pooled across runs it looked
    significant (5 vs 15, p = 0.0147); paired by task it is **p = 0.25**, the whole asymmetry sits in
    **2 of 16 tasks**, and **every out-of-scope run in the corpus was a failed run**. It was a
    restatement of the success result on two tasks, not independent corroboration of it.
  - The **output-token efficiency advantage is withdrawn** — pooling success-only runs across arms with
    different success *compositions* manufactured it (−8.3% pooled → **−0.3% paired, p = 0.80**).
    Wall-clock survives pairing (−12.6%) but at **p = 0.21**, so it is stated as directional and
    unpowered, never as a win.
  - **"The gap widened when we extended the run" is corrected to "the gap stayed stable."** The
    cumulative series is 12.5 / 15.6 / 12.5 / 14.1 / 15.0 pp — the R=3 baseline was a local minimum, so
    the "widening" was a two-point read of a wobbling series. The honest claim is stability across a 5×
    increase in runs. This wording shipped in the 0.1.8 notes and in `docs/LANDSCAPE.md`; both are fixed.
  - **A protocol deviation is now on the record:** 3 of 80 ON-arm runs used `claude-opus-4-8` rather than
    the pinned `claude-fable-5`, all on one task, none in the OFF arm. Dropping them: +14.84pp,
    **p = 0.0781 — unchanged**. It did not move the result; it was still a defect not to disclose it.
  - Minor: the battery had **5** saturated tasks, not 6 (the sixth was a mid-range tie). The
    "only 6 of 16 tasks could move" power argument is unaffected.

  Net: **success rate is the only signal that A/B produced**, and it is trending, gate-unmet, and
  parked. No public claim rested on the withdrawn secondaries. The full numbered amendment is on the
  private study record (the 160-run corpus is not published).

- **Seven places in the docs said PowerShell wasn't vetoed, after we had shipped the veto.** This is the
  inverse of the usual failure — the documentation *understated* the product — but a false statement
  about a safety guarantee is a defect in the one artifact class that cannot have them, and a Windows
  user reading the install banner would have believed they were unprotected when they were not. The
  worst offender was the **bootstrap text written into your repo's own agent context**, so the agent
  itself was told the channel was ungated. All corrected, each one naming the residual before the
  coverage. Found by the clean-venv smoke test, which prints the banner a real installer sees.

### Fixed

- **A release gate blocked on our own study artifact.** `results/class_fragmentation_v1/replay.py`
  hardcoded a maintainer-specific transcript path, which tripped the denylist gate and made the replay
  unreproducible for anyone else. It now derives the path from the repo you are standing in, so the
  harness runs against *your* corpus.
- `docs/CLAIMS.md`'s organism test count refreshed 357 → **370** (the ledger nothing may exceed cannot
  itself be stale). Suites this release: **99** frozen kernel-lock · **370** organism · **49** battle ·
  **37** cerebral-substrate.

### Docs

- **A negative result kept, as usual: the classifier upgrade we expected to win, lost.** Replaying 37
  real transcripts through both classifiers cold, judged by *consequence* (do the prompts a class groups
  actually lead to the same downstream work?) rather than by eye: the **shipped lexical classifier is
  the best measured option**, the semantic variant is **falsified** as an upgrade — it cut class count by
  fusing 24 unrelated classes on conversational register — and the persistent-classifier daemon is
  **retired** with no prize behind it. Class fragmentation is not shown to be a defect.
  (`results/class_fragmentation_v1/`)
- **`docs/LANDSCAPE.md` gains "earned memory vs retrieved memory."** Graph-structured memory is a healthy
  and growing line of work, and the framing is right. The one axis we differ on: that memory is usually
  **retrieved from** and judged by a proxy; ours is **earned into**, and retrieval alone changes nothing.
  Same substrate, opposite discharge. We have not proven the earned version pays off — that is the A/B
  above, still parked at 0.

## [0.1.8] — 2026-07-20

A positioning and honesty pass. **No code changed** — no immune kernel, no C1–C7 lock, no hook behavior,
no API. Safe upgrade, and skippable if you only run the organism.

An outside reviewer put this project on a shelf next to named alternatives and concluded it was "not yet
ready as a primary tool." That reading was correct. Rather than argue, we wrote the shelf down ourselves.

### Added

- **`docs/LANDSCAPE.md` — where this actually sits.** Agent-safety tools are usually compared by feature
  list; the useful axis is **altitude** — where in the call path the check runs, because that decides what
  it survives. Prompt rules, detection, proxy/gateway control planes, dialog rails, and in-process
  execution refusal (us) are different layers, not competing answers. A gateway cannot see a call that
  never leaves the process; a detector that flags a command still needs something to refuse it. We are the
  refusal, and a floor is only useful if you also have the rest of the building. The page names no
  vendors — that is a claim about someone else's software, and it goes stale.
- **Host support stated plainly**, as a status table rather than a feature list: Claude Code supported;
  Cursor a soft, fail-open, user-bypassable shim; **Codex** and **Kimi Code** named as near-term targets;
  any MCP client gets the memory organ and **not** the hook gate. If your host is not in the supported
  row, you get memory and no gate — better to know before installing than after.
- **The multi-repo estate written up as what it is**: the differentiator that exists *today*. Most agent
  tooling is single-repo by construction; developers are not.

### Changed

- **The A/B result is now published in the positioning docs, not just the ledger** — 0.625 vs 0.475, a
  +15pp gap ~~that widened on extension~~ [**corrected 2026-07-22 → "that stayed stable"; see
  Unreleased → Corrected**], **p = 0.0781 against a pre-registered gate of p ≤ 0.05, openly
  unmet**, plus the honest reason it is underpowered (short timeline, one maintainer, only 6 of 16 tasks
  able to move at all). Trending, on a real control, reported as trending. A directional result sold as a
  win would be the exact failure this project exists to avoid.
- **Commercialization material withdrawn from the public tree.** `docs/PRODUCT.md` is no longer published,
  the README's Free-vs-Paid table is replaced by a plain statement that the whole local body is
  Apache-2.0, and forward-looking product language in ADR-011/012 was softened. The decisions and the
  boundary mechanism are unchanged and nothing was superseded — both ADRs carry a dated note saying the
  wording was touched. **"Never paywall safety" survives verbatim**; it is the load-bearing law.

### Fixed

- Four dangling documentation links from the withdrawal above — two of which only surfaced by building the
  derived public tree and grepping the *artifact*. A grep over the source docs reported clean. The release
  gates also reported READY: they check secrets, license, IP disclosure, wheel purity, and worktree
  cleanliness — **not link integrity**. Another instance of the standing rule that a green gate proves the
  tree is publishable, not that it is correct.
- Issues [#12](https://github.com/dcnconsult/sentAInce/issues/12) and
  [#13](https://github.com/dcnconsult/sentAInce/issues/13) closed — shipped in 0.1.7 and left open for
  three days.

## [0.1.7] — 2026-07-17

Two community-issue features and a documentation pass that finally gives the body page a face. No change
to the immune kernel, the C1–C7 lock, or hook behavior — safe upgrade.

### Added

- **`sentaince why` — the organism shows its work** ([#13](https://github.com/dcnconsult/sentAInce/issues/13)).
  A read-only renderer that reconstructs, for a recent earned habit, the exact route behind it, which past
  successes still back each step, the notebook credit, and the tamper-proof audit segment **re-verified from
  disk** (a silently edited record renders `CHAIN BROKEN`). Reachable three ways: `python -m
  exocortex.provenance`, `sentaince why`, and a **"why?"** link on the body page (`/api/provenance/<repo>`).
  It never writes anything.
- **PowerShell-aware somatic recognizer** ([#12](https://github.com/dcnconsult/sentAInce/issues/12)). The
  lethal-command vocabulary, mirrored into PowerShell idiom (cmdlet, alias, and abbreviation forms, with
  `-EncodedCommand` unwrapping). Shipped **importable but unwired** by design — the hook routing is under a
  control-plane pin and lands separately; a test asserts it stays unwired. Closes the honesty gap where
  Windows PowerShell commands were audited but not yet recognized.

### Docs

- The body page finally has **screenshots** — a working organism (every color the doctrine defines) and a
  fresh cold-start deploy (all outlines — *nothing fakes green*). The README, QUICKSTART, and STORY now lead
  with `sentaince body` as the visible payoff instead of routing new users to a Docker dashboard.
- The `sentaince` command (`status` / `body` / `why`) is documented for the first time; the quickstart uses
  the friendly console scripts.
- A real-use example of the **epistemic VERIFY** gate pausing a high-stakes action (README "See it work").
- Fixed real stale data: Python ≥ 3.10 → 3.11 (matches `pyproject`); the semantic classifier is opt-in, not
  "the default"; the repo-feeder is shipped, not "planned."
- Fixed the blank **somatic-veto demo**: the GIF rendered as a title bar over black in browsers (a disposal/
  transparency encoding fault); replaced with a flattened PNG of the same demonstration.

### Tests

- Organism suite 320 → 357 (12 body/estate/CLI + 5 provenance + 32 PowerShell-recognizer contract tests).
  The 99-test kernel lock is untouched.

## [0.1.6] — 2026-07-17

The face release. No change to the immune kernel, the C1–C7 lock, or any hook behavior — this release
gives the organism a face and a voice you don't need Docker to see.

### Added

- **The body page.** The exporter's home (`:9109/`) now draws **one human silhouette per repo**, each
  organ region colored by a live, thresholded raw vital — head = sleep, heart = stamina, chest shield =
  immune, arms = muscle memory, book = notebook. Every color prints the rule that produced it beside the
  number (the rules are [`docs/COLOR_DOCTRINE.md`](docs/COLOR_DOCTRINE.md)); organs whose own gauge said
  the prize was modest render **gray (dormant)**, and organs that simply haven't seen data render as a
  dashed outline — **nothing ever fakes green**. The knobs page moved to `/control`, one click away.
- **A bare `sentaince` command.** `sentaince status <repo>` prints the vitals voice line — the promised
  fallback for environments where the session-start `systemMessage` doesn't render — and
  `sentaince body <repo>` starts the exporter (loopback, zero dependencies) and opens the body page.
  Unknown subcommands dispatch **lazily** to the new `sentaince.commands` entry-points group, so
  third-party packages can add subcommands — and a broken plugin can never break `status` (test-pinned).
- **Onboarding from the dashboard.** Sibling git repos with no organism appear on the body page asleep,
  with a copy-paste deploy command. Deploying stays a deliberate CLI act — the web plane never executes it.
- **The estate file.** `~/.exocortex/repos.json` is now the first-class, documented multi-repo registry
  ([`docs/ESTATE.md`](docs/ESTATE.md)): a `version` key, an ignore-unknown-keys rule, and a
  preserve-unknown-keys-on-write rule (both test-pinned), plus a bounded web editor on `/control` behind
  the exporter's existing write guards. `/api/vitals` now carries `schema_version` and evolves
  additively from here.

### Tests

- 12 new contract tests (`exocortex/tests/test_body_estate_cli.py`): the cold-body negative control
  (an empty repo renders outlines, never green — this control caught and fixed a fake-green immune
  state during development), the estate round-trip rules, dormant discovery, and the lazy-plugin proof.
  Organism suite 308 → 320; the 99-test kernel lock untouched.

## [0.1.5] — 2026-07-16

The honesty release. Three of these are bugs that only ever manifested **outside** the development
repo — which is exactly why they survived four releases.

### Fixed

- **The organism was dead on arrival for every `pip install` user.** `deploy install` defaulted to
  `integrity=enforce`, but the kernel-lock baseline covers `vendor/kernel/**`, which **is not in the
  wheel**. So 56 of its 66 entries were structurally absent, `verify_kernel()` returned `ok=False`, and
  the apoptosis fired — **`exit 1` on every single SessionStart**, with empty stderr. Memory never
  initialised. `UserPromptSubmit` still returned 0, so it *looked* alive while never waking up.
  Confirmed in a clean venv: SessionStart `1 → 0`, and session state is now seeded.
  Integrity ships **`off`**, restoring the Genome's own default and its stated reason — *"Ships DORMANT
  so a stale baseline never bricks dev."* `--integrity enforce` still works for a full checkout that
  actually carries `vendor/kernel/`.
- **Every prompt paid a ~10 second tax.** The `semantic` cue-classifier was the default, and each hook
  is a fresh process — so MiniLM reloaded *on every prompt*, not just the first. Measured **10.15 s →
  0.125 s** (a fully-warm second run still cost 9.81 s, which is how we know it was never a cold-start
  problem). `lexical` is now the default; **`semantic` is opt-in** and, for the first time, actually
  installable: `pip install sentaince[embed]`. Its measured accuracy advantage is unchanged and one
  config key away. See [#4](https://github.com/dcnconsult/sentAInce/issues/4).
- **Hooks were being killed at 30 s.** The settings generator never emitted a `timeout`, so hand-set
  values were stripped on every re-deploy and hooks fell back to the host default — surfacing as
  *"hook timed out after 30s — output discarded"*. Now emitted explicitly.

### Added

- **The organism can finally talk to you.** It had no user-facing channel at all: everything it emitted
  went to the *model*, and the one visible event — a refusal — fires about **once per 1,100 tool calls**.
  A working install and a broken install produced identical observations. SessionStart now says so:

  ```
  🧬 sentaince: mode=observe · 1266 routes earned
  🧬 sentaince: mode=observe · no routes yet — earning starts on your first exit 0
  ```

  Rare and earned — once per session, never chatty. It changes nothing about your agent's behaviour;
  the model doesn't even see it.
- **The estate view — every repo, side by side.** Memory is earned per-repo and never crosses between
  them, but *orientation* travels:

  ```bash
  python -m exocortex.orient --estate --projects-root /path/to/your/projects
  ```

  Each repo gets a **credibility grade** (High / Medium / Low / Unknown) computed at read time from live
  probes — git, tests, real mtime — and the drift between what a repo *declares* and what the disk
  *shows*. A capsule carries no grade of its own: a repo cannot vouch for itself. File-based,
  stdlib-only, read-only. No database, no daemon.

### Changed

- Docs that claimed `semantic` was the default are corrected — including one file that contradicted
  itself, saying "the default" in prose while its own table said `lexical`.
- The README now leads with the 30-second, no-install demo instead of burying it below the fold.

### Internal

- A test now pins `genome.py` DEFAULTS against the shipped `exocortex_config.json` mirror. The classifier
  fix looked applied and did nothing for an hour because the shipped config silently won — two sources of
  default truth drift, so now it's a failing test instead of a mystery.

## [0.1.4] — 2026-07-09

Write-integrity (ADR-020): fail-open for the agent, fail-closed for the memory store. The unlocked
two-process deposit race lost **21 of 50 deposits (42%)**; under the lock, zero. Atomic replace,
quarantine-not-clobber, and a cross-process colony lock.

## [0.1.3] and earlier

See the [GitHub Releases](https://github.com/dcnconsult/sentAInce/releases) page.
