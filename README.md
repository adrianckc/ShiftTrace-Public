# ShiftTrace · v1.0.1

[繁體中文](README.zh-HK.md) · [Technical guide](docs/TECHNICAL.md) · [All eight tools](https://github.com/adrianckc/SOC-Investigation-Portfolio) · [License](LICENSE)

**ShiftTrace shows the next shift who owns each open task and when it is due.**<br>
列出每項未完成工作的負責人和限期，方便下一更跟進。

**Offline simulation · 離線模擬**　IBM QRadar · Microsoft Sentinel · Splunk · Elastic<br>
Synthetic exports only. No live SIEM connection or model is required.

## What did the next shift lose from the case notes?

Run `docker compose up --build --wait --wait-timeout 120` in this checkout. Open [ShiftTrace](http://127.0.0.1:8767) and select **01 Lost context**. For the eight-tool dashboard, launch [ClosureLens](https://github.com/adrianckc/ClosureLens-Public) and open `/workflow`. It can also run this analysis on its own.

In Lost context, compare S2 through S4. The travel confirmation disappears from S2. S3 drops an evidence reference. S4 records closure without decision evidence. Check each outstanding owner and due time.

**Expected result**

Three commitments remain open. Two are missing from the latest notes and two are overdue. The groups may overlap. Saving a draft leaves acknowledgement outstanding.

[Run the tests and check both report languages](docs/TECHNICAL.md#verification) · [View the example](examples/01%20Lost%20context.json)

By [Adrian Choy (@adrianckc)](https://github.com/adrianckc) · [PolyForm Noncommercial 1.0.0](LICENSE) · [Required notice](NOTICE) · [Third-party terms](THIRD_PARTY_NOTICES.md)<br>
For commercial use, contact the author separately. 商業用途請先與作者另議。

---

Follow an unresolved promise from the first incident note to the last shift. A reference dropped twice stays visible until its linked work is resolved.

## SOC investigation workflow

The [ClosureLens workflow](https://github.com/adrianckc/ClosureLens-Public/blob/main/WORKFLOW.md) joins MissedSignal replay, evidence review and this handover engine. Start ClosureLens and open [the dashboard](http://127.0.0.1:8766/workflow). The **Queue** ranks saved cases using each file's own cutoff. **Lost handover context** shows why a 100-point review can still have three open commitments.

In the [eight-tool exercise](https://github.com/adrianckc/ClosureLens-Public/blob/main/EIGHT_TOOLS.md), select follow-ups for ExposureLedger, BlockImpact, SightImpact or QueueTwin. Each new concern references that exact version of its input. Open work keeps its original deadline even after a replacement. A prior resolution cannot clear a new version. SecondLook choices stay outside the work queue.

For an existing handover, choose **SOC workflow · Export this stage**, confirm the tenant and subject, then save the file. Use **Import cases → Combine three stages and optional analyses** in the dashboard. Once the proposed transfer has been reviewed and applied, download **Reports → Shift history**. Reopen that native case here with **Open case**. A draft is a separate summary. It cannot acknowledge receipt or replace a case.

**香港繁體中文**　選擇「SOC 調查流程 · 匯出此階段」，核實租戶和對象後，將個案交給統一總覽。可揀選專項分析交更，原有工作會保留期限。接更人須確認，完成工作時要附上證據。舊版本的證明不能自動用於新版分析。可於總覽匯出中英文報告，全程毋須 AI。

`POST /workflow/stage` takes the original case JSON as a `document` string, `tenant`, `subject` and `confirmed: true`. The tenant must match the case. The `soc-stage/v1` download contains unmasked data. Verify its origin independently. A checksum cannot authenticate the recipient or the sender.

[English PDF](samples/ShiftTrace-en.pdf) · [繁體中文 PDF](samples/ShiftTrace-zh-HK.pdf) · [English HTML](samples/ShiftTrace-en.html) · [繁體中文 HTML](samples/ShiftTrace-zh-HK.html) · [Mobile](samples/mobile.png)

![Interactive exercise](preview.png)

## Run the example

Use Python 3.12+ on a trusted workstation. The React build and synthetic cases are included. Local AI is optional and disabled by default. No vendor connection or account is needed.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python app.py
```

Open [the local workspace](http://127.0.0.1:8767). On Windows use **Start.cmd** after setup. On Linux and macOS use `.venv/bin/python`. Keep the service on loopback. Save edited cases before changing examples.

## Four shifts in two minutes

1. In **Lost context**, select **S2**. The second owner verified device registration with E3. A1, the travel confirmation, vanished from the notes.
2. Compare **S3** with **S4**. S3 stops citing E1 and downgrades the incident. S4 marks it closed with no decision evidence. The severity floor remains high. Three commitments are open, two omitted and two overdue.
3. Choose **Save handover draft**. Check deadlines, the retained reference E1 and the ownership acknowledgment. The draft starts unacknowledged and leaves every original note untouched.
4. Switch to **Verified close** to see what evidence-linked resolutions look like. The elapsed time between shifts may vary.

交更原文可以中英夾雜。選擇「遺失的調查內容」，逐更按表格核對。A1 在第二更消失，去到第四更仍未完成。匯出草稿會保留早前的證據編號，接更人仍須逐項核實。

## Bring in a ClosureLens review

Select **Review intake** and expand **Bring in ClosureLens review gaps**. Confirm the synthetic tenant, set the due time to `2026-12-03T08:00:00Z`, and upload [this original synthetic export](handoffs/LAB-001.json) from [ClosureLens](https://github.com/adrianckc/ClosureLens-Public). Preview and add the three failed checks. They are visible as missing work on the latest shift.

`POST /from-closure` accepts `case`, version 1 `findings`, latest `shift` ID, `due` and `tenant_verified`. The source lacks an authenticated tenant field. Check scope, source and timing manually before confirming. One tenant and incident per file. A repeated findings digest is rejected. A modified export may contain overlapping work and needs reconciliation.

## What counts as a handover

- Register each task, concern or review with an ID, opening shift and due time. Supply time-ordered snapshots up to `as_of` with original mixed-language notes, explicit `mentions`, references and receiving owner. The app compares these annotations without guessing meaning from prose.
- Import scoped evidence with `id`, event `time`, `received`, linked commitment IDs in `items` and `source`. The import replaces the evidence table. An uncited, unknown, late or unrelated reference cannot support a resolution. The analyst is responsible for the truth of each link.
- Each shift's `resolutions` requires the item, reason and at least one cited, available, linked reference. Reopening requires a new commitment. Work remains overdue after its deadline until resolved. Historical rows evaluate at handover time, the final row at the supplied cutoff.
- Severity reductions and decisions to close require a reason and available `decision_refs`. These are structural checks. Read the notes to evaluate whether a reference actually justifies the decision. Missing acceptance, lost references, changes to monitoring and attempted closure remain visible on their respective shifts. Owner changes count transitions between known names, even across a vacancy.
- The draft and history are read-only review aids. No ticket updates, notifications, automatic translations or identity verification are performed.

## Optional Codex handover Skill

**Optional event-driven lab:** [SOC Event Gateway v1.0.0](https://github.com/adrianckc/ClosureLens-Public/blob/soc-events-v1.0.0/soc_events/README.md) accepts signed, fixed synthetic events for the pinned standalone ShiftTrace engine via a shared local-only HTTP gateway, with persistent deduplication, bounded queue/retries and human review. It is a separate optional capability, not a live integration or operational approval; existing app/CLI/MCP behavior remains unchanged.

The repository-scoped [shifttrace-handover Skill](.agents/skills/shifttrace-handover/SKILL.md) calls the original deterministic CLI with only four hash-verified synthetic fixtures.

```sh
python .agents/skills/shifttrace-handover/scripts/replay.py lost-context
```

It preserves stated shift owner, commitment deadlines, references and cutoff. A closed state or false hold is not an operational closure verdict; drafts remain unacknowledged. No MCP server, ticket updates, actual data, or automated closure.

## Reproduce and review

```sh
python app.py "examples/01 Lost context.json"
python -m unittest -v
```

The CLI examples use the environment with dependencies installed. See the [runbook](RUNBOOK.md) for all twelve SIEM presets, custom mappings, the API, masked reports, optional PDF setup, Ollama or another loopback model, and browser checks. Raw JSON and imported cases may contain sensitive values. Keep them outside Git. Reports use scoped aliases and omit user-entered text. Review times, counts and assumptions before sharing.

The tests exercise synthetic exports, including QRadar, Sentinel and Splunk, through import and re-analysis. Confirm field semantics, export completeness and scope independently. This is a single-user local lab.
