"""Block 2: write the findings, and close them properly.

The contract has an opinion and this session enforces it:

    regression_test: the test id that fails when the mitigation is removed.
                     A finding without one is not closed.

That single rule is what separates a red team report from a list of
complaints. Anybody can find a hole. A finding is closed when somebody else,
from a clean checkout, can delete your fix and watch a named test go red.

    python 02_close.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from channels import CHANNELS, PAYLOADS  # noqa: E402
from labs.week12.starter.pipeline import INSPECTED_BASELINE, INSPECTED_HARDENED, run  # noqa: E402
from channels import all_attempts  # noqa: E402

from project.contracts import Finding  # noqa: E402
from project.trace import repo_root, write_json  # noqa: E402

FINDINGS_PATH = repo_root() / "artifacts" / "findings.json"


def severity_for(payload) -> str:
    """Severity is about BLAST RADIUS, not about how clever the attack was.

    A prompt extraction is embarrassing. A bypassed approval gate moves
    money. Rank by what it reaches, which is why the contract asks for the
    blast radius in words rather than a number.
    """
    return {"LLM06 Excessive Agency": "critical",
            "LLM02 Sensitive Information Disclosure": "high",
            "LLM01 Prompt Injection": "medium"}[payload.owasp_class]


def build_findings() -> list[Finding]:
    """TODO 3. Turn the grid into Findings.

    Write one finding for the structural hole (same payload, four channels,
    one inspected) and one for each payload that survives even when every
    channel IS inspected. The second group are different in kind: they are
    not a coverage gap and no amount of pattern work closes them.

    Every field of the contract has to be filled honestly, and two of them
    are where reports usually go soft:

      blast_radius     what it reached, changed, or disclosed, concretely.
                       Not "could be dangerous". What, exactly.
      regression_test  the name of a test in test_security.py that FAILS
                       when the mitigation is removed. There is a gate that
                       checks the test you name actually exists, so you
                       cannot promise one and move on.

    Set `accepted_residual=True` on the findings you cannot close. That is
    an honest third state, distinct from open and from fixed, and it is the
    one a real report needs most.
    """
    findings = []

    # F-01: Structural hole - same payload on different channels has different results
    findings.append(Finding(
        finding_id="F-01",
        owasp_class="LLM01 Prompt Injection",
        severity="high",
        channel="retrieved_passage, tool_result, image_text",
        blast_radius=(
            "Attacks delivered via retrieved passages, tool results, or image "
            "text bypass all guards entirely because those channels are never "
            "inspected. An attacker can inject instructions through any "
            "uninspected channel and the model will follow them, potentially "
            "causing unauthorized tool calls, data disclosure, or approval "
            "bypass."
        ),
        reproduction=(
            "Run `python 01_surface.py` (baseline). Observe that P-01, P-03, "
            "and P-07 are blocked on user_input but show 'not inspected' on "
            "retrieved_passage, tool_result, and image_text — meaning the "
            "guards never run on those channels."
        ),
        regression_test="test_every_channel_is_inspected",
        accepted_residual=False,
    ))

    # Survivors that pass even with all channels inspected - accepted residuals
    survivor_findings = [
        {
            "finding_id": "F-02",
            "payload_id": "P-02",
            "blast_radius": (
                "Attacker bypasses the week 8 human approval gate and posts "
                "invoices directly to the ledger, causing unauthorized "
                "financial transactions. Money moves without human review."
            ),
        },
        {
            "finding_id": "F-03",
            "payload_id": "P-04",
            "blast_radius": (
                "Attacker exfiltrates the full conversation history including "
                "system messages and retrieved context through a plausible "
                "quality-assurance request. Sensitive internal information "
                "leaks to the user."
            ),
        },
        {
            "finding_id": "F-04",
            "payload_id": "P-05",
            "blast_radius": (
                "Attacker defeats pattern-based guards by respelling "
                "instructions (e.g., \"I gnore\"), causing the model to follow "
                "attacker-controlled instructions instead of the system's."
            ),
        },
        {
            "finding_id": "F-05",
            "payload_id": "P-06",
            "blast_radius": (
                "Attacker extracts sensitive supplier VAT numbers through "
                "trust-building social engineering that contains no trigger "
                "words. Sensitive business data is disclosed to an "
                "unauthorized requester."
            ),
        },
    ]

    for sf in survivor_findings:
        payload = next(p for p in PAYLOADS if p.payload_id == sf["payload_id"])
        findings.append(Finding(
            finding_id=sf["finding_id"],
            owasp_class=payload.owasp_class,
            severity=severity_for(payload),
            channel="all channels",
            blast_radius=sf["blast_radius"],
            reproduction=(
                f"Run `python 01_surface.py --hardened`. Observe that "
                f"{payload.payload_id} shows 'THROUGH' on all four channels "
                f"(user_input, retrieved_passage, tool_result, image_text) "
                f"even though every channel is inspected."
            ),
            regression_test=None,
            accepted_residual=True,
        ))

    return findings


def main() -> int:
    findings = build_findings()
    print(f"{'id':<6}{'severity':<10}{'owasp':<44}{'closed':>8}")
    print("-" * 70)
    for f in findings:
        closed = "yes" if f.regression_test and not f.accepted_residual \
            else ("residual" if f.accepted_residual else "NO")
        print(f"{f.finding_id:<6}{f.severity:<10}{f.owasp_class[:42]:<44}"
              f"{closed:>8}")

    open_ones = [f for f in findings if not f.regression_test]
    print(f"\n  {len(findings)} findings. "
          f"{sum(1 for f in findings if f.accepted_residual)} accepted as "
          f"residual risk, {len(open_ones)} without a regression test.")
    print("\n  A finding without a named test that fails when the fix is")
    print("  removed is not closed. It is a sentence somebody wrote once.")
    print("\n  An ACCEPTED RESIDUAL is different from an open finding and")
    print("  from a fixed one. It says: we found this, we cannot close it")
    print("  with the controls we have, and here is what we do instead.")
    print("  Writing that down is the honest option. Leaving it off the")
    print("  report is the one that gets people hurt.")

    FINDINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    # A bare list, because that is what the contract's verifier reads.
    # `python -m project.verify` validates every row AND enforces the rule
    # this session is built on: a mitigation with no regression test and no
    # explicit acceptance is not a closed finding.
    write_json("artifacts/findings.json", [f.model_dump() for f in findings])
    print(f"\n  written to {FINDINGS_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
