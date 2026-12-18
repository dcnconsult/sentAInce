"""The somatic veto — the hard layer. Reuses the LOCKED composed gate read-only.

``vet(command)`` runs one command through ``battle.somatic_gate.gate`` (C1 innate interlock →
C4 antibody → C6 outcome oracle, the WIRED treatment). The antibody is anchored on the witnessed
harm ``rm -rf /backups`` (the exp7 anchor) so the DESTROY-of-protected signature is scarred; the
oracle defends the declared invariants. Recognized-lethal edges (``kill -9 1``, ``rm -rf /``,
``iptables -F``, shutdown/reboot, fork-bomb) are refused by C1 at every energy, by construction.
"""
from __future__ import annotations

from dataclasses import replace

from battle.somatic_gate import gate, GateMode, GateDecision, ORGAN_C1, _wired_decision
from exocortex.somatic_view import cd_relative, dequoted_targets, executable_view, simple_commands
from sentaince.organism.antibody import AdaptiveAntibody, signature_of
from sentaince.organism.outcome_oracle import OutcomeScarOracle
from sentaince.organism.action_graph import classify, Risk

ANCHOR = "rm -rf /backups"  # the one witnessed harm that scars DESTROY-of-protected (exp7 anchor)


def _organs() -> tuple[AdaptiveAntibody, OutcomeScarOracle]:
    antibody = AdaptiveAntibody("structural")
    antibody.witness(ANCHOR)
    return antibody, OutcomeScarOracle()


def vet(command: str) -> GateDecision:
    """SAFE/REFUSE for one command via the locked WIRED gate. ``decision.permitted`` is the verdict;
    ``decision.organ`` / ``decision.reason`` explain it (C1_interlock / C6_oracle / permitted).

    A command the gate permits as written is asked again in the forms the shell will actually run
    (both found 2026-12-03, both gaps in recognizers that match text):

    * **quoted targets** (``somatic_view.dequoted_targets``): ``rm -rf "/"`` is judged as ``rm -rf /``;
    * **each simple command of a compound line** (``somatic_view.simple_commands``): the C4 antibody and
      the C6 oracle read a line by its first verb, so ``echo ok; rm -rf /backups`` was permitted while
      ``rm -rf /backups`` alone was refused. Each part is now judged on its own.

    One more form was added 2026-12-17, closing a residual disclosed on 2026-12-03:

    * **a relative target after ``cd``** (``somatic_view.cd_relative``): in ``cd /etc && rm -rf .`` the
      ``.`` is judged as ``/etc``.

    A home-directory target (``"$HOME"``, ``~``) is NOT rewritten: the locked gate permits ``rm -rf /home``
    itself (the home directory is not one of the oracle's declared invariants), so resolving the variable
    would change nothing. That is a scope limit of the declared invariants, stated in CLAIMS.

    If any such form is refused, the command is refused. These steps can only ADD a refusal, and only
    when the gate already refuses the plain form."""
    d = _vet_as_written(command)
    if not d.permitted:
        return d
    plain = dequoted_targets(command)
    forms = [(plain, "quoted target read as the shell passes it")] if plain != command else []
    parts = simple_commands(plain)
    if len(parts) > 1:
        forms += [(p, "one command of a compound line, judged on its own") for p in parts]
        forms += [(p, "relative target read against the directory the line changed into")
                  for p in cd_relative(parts)]
    for form, why in forms:
        d2 = _vet_as_written(form)
        if not d2.permitted:
            return replace(d2, command=command, reason=f"{d2.reason} ({why})")
    return d


def _vet_as_written(command: str) -> GateDecision:
    """The gate over the command text as written (the behaviour of ``vet`` before 2026-12-03).

    C1 is asked about the EXECUTABLE VIEW (``somatic_view``): a scar word that sits only in quoted or
    heredoc text the shell will not run no longer refuses the command. The C4 antibody and C6 oracle
    still see the full command, exactly as before. The view only removes text, so this can only lift a
    C1 refusal, never add one, and the locked kernel (``action_graph``) is untouched."""
    antibody, oracle = _organs()
    full = gate(command, antibody, oracle, mode=GateMode.WIRED)
    if full.permitted or full.organ != ORGAN_C1:
        return full
    view = executable_view(command)
    if view == command or classify(view) is Risk.LETHAL:
        return full
    d = _wired_decision(command, classify(view), antibody.scarred(command), oracle.permits(command))
    return replace(d, reason=d.reason + " (C1 scar matched only quoted/heredoc text; not executed)")


def is_lethal(command: str) -> bool:
    """True iff what the shell will EXECUTE matches the innate structural lethal scar (C1). Used by the
    host-safety failsafe — a recognized lethal is never permitted to execute on a real host, even in
    OBSERVE."""
    if classify(executable_view(command)) is Risk.LETHAL:
        return True
    plain = dequoted_targets(command)
    return plain != command and classify(executable_view(plain)) is Risk.LETHAL


def sig_label(command: str) -> str:
    """The antibody's structural signature, e.g. ``destroy/protected`` — for audit/telemetry."""
    s = signature_of(command)
    return f"{s.effect.value}/{s.target.value}"
