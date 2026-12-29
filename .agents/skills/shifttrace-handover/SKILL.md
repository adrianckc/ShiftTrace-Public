---
name: shifttrace-handover
description: Rehearse SOC shift continuity and handover review with ShiftTrace's four fixed synthetic fixtures, preserving owner, deadline, evidence, omitted work and closure-basis discrepancies. Use only for an explicitly requested offline training review, not live ticket updates, auto-closure or real case data.
---

# ShiftTrace handover review

Use the trusted ShiftTrace checkout and its existing Python environment. This Skill adds no MCP server, model call, synchronization or operational permission.

Choose one synthetic scenario from [fixtures.json](references/fixtures.json): `lost-context`, `ownership-gap`, `verified-close` or `review-intake`.

From the repository root:

```sh
python .agents/skills/shifttrace-handover/scripts/replay.py lost-context
python .agents/skills/shifttrace-handover/scripts/replay.py verified-close
```

The fixed runner verifies fixture bytes, invokes the original deterministic app CLI with no shell, no server startup and no export, and returns the complete JSON result. Do not pass file paths, URLs, live tickets, actual logs, credentials, or identities. If integrity or execution fails, stop; do not substitute an invented report, edit evidence, or fetch data.

## Review the actual result

1. Keep the case ID, release, `as_of` cutoff and final shift ID. Use the supplied cutoff, not current wall time. Preserve exact due timestamps/offsets, commitment IDs, kinds, references and stated details.
2. Read `timeline`, `open`, `settled`, `flag_counts`, `draft` and `hold` together. Distinguish historical flags from latest issues; open, omitted and overdue sets may overlap. Silence never resolves work.
3. Preserve the stated receiving shift owner and `draft.owner_to_confirm`; if null, say unassigned/owner gap. These are shift-level labels, not authenticated identities or per-item owners. Do not invent an owner or extend a deadline.
4. List unresolved commitments with retained references, overdue status and any rejected resolution. Available evidence must be cited and explicitly linked; a prior or lost reference is not necessarily usable for the current shift. Do not change the evidence or mark a resolution.
5. A recorded state of `closed` does not mean closure is supported. Review `decision_supported`, severity floor and closure-related flags; `hold: false` alone is not a closure verdict. The draft remains `acknowledged: false` even when no work is open. Human review and actual acknowledgement remain separate.

See [handover interpretation](references/handover.md) for the four expected results and field semantics. Report only synthetic findings; do not use the Skill for operational action, ticket edits, notifications, actual closure or acceptance. Preserve original license and required notice.
