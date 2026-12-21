def describe(c, r, tr, stamp):
    rows = r["timeline"]
    work = r["draft"]["work"]
    aliases = {t["id"]: "W" + str(i + 1) for i, t in enumerate(c["commitments"])}
    levels = tr(["Low", "Medium", "High", "Critical"], ["低", "中", "高", "極高"])
    kinds = tr(
        {"action": "Action", "concern": "Concern", "review": "Review"},
        {"action": "行動", "concern": "疑點", "review": "覆核"},
    )
    m = r["metrics"]
    n = len(rows)
    missing = m["Missing now"]
    churn = m["Transfers"]
    return dict(
        title=tr("Shift handover review", "交更完整性覆核"),
        status=tr("Restore context before closure", "結案前須補回交更內容")
        if r["hold"]
        else tr("Latest record passes structural checks", "最新紀錄通過結構檢查"),
        summary=tr(
            f"The review covers {n} shift{'s' if n != 1 else ''} and {churn} ownership transfer{'s' if churn != 1 else ''}. "
            f"At {stamp(r['as_of'])}, the latest record omitted {missing} open item{'s' if missing != 1 else ''}. "
            "Compare the cited evidence with the original notes.",
            f"共檢查 {n} 更，負責人更替 {churn} 次。截至 {stamp(r['as_of'])}，最新紀錄遺漏 {missing} 項未完成工作。請對照原文及所引用證據。",
        ),
        metrics=list(
            zip(
                tr(["Open", "Omitted now", "Overdue", "Transfers"], ["待辦", "最新遺漏", "逾期", "轉交"]),
                m.values(),
            )
        ),
        checks={
            "RESTORE": tr(
                "Reinstate omitted commitments and their original references.",
                "補回遺漏的跟進事項及原始證據編號。",
            ),
            "ACK": tr(
                "Confirm the receiving owner and agree on due times.",
                "確認接更負責人及每項工作的到期時間。",
            ),
            "BASIS": tr(
                "Check the rationale behind each severity change and closure.",
                "核對每次風險降級及結案的理據。",
            ),
        },
        limit=tr(
            "Mentions, scope and evidence links are analyst annotations. A linked reference alone cannot establish that an issue was resolved.",
            "範圍、跟進事項及證據連結由分析員標註。引用證據本身無法證明問題已解決。",
        ),
        tables=[
            (
                tr("Shift history", "交更歷程"),
                tr(
                    ["Shift", "Time", "Severity", "Open", "Omitted", "Lost refs", "Issues"],
                    ["更次", "時間", "嚴重性", "待辦", "遺漏", "缺失引用", "問題"],
                ),
                [
                    (
                        i + 1,
                        stamp(s["time"]),
                        levels[["low", "medium", "high", "critical"].index(s["severity"])],
                        len(s["open"]),
                        len(s["omitted"]),
                        len(s["lost_refs"]),
                        len(s["issues"]),
                    )
                    for i, s in enumerate(rows)
                ],
            ),
            (
                tr("Carry forward by due time", "按限期排列的待辦事項"),
                tr(
                    ["Item", "Type", "Due", "Linked refs", "Overdue"],
                    ["事項", "類別", "到期", "相關引用", "逾期"],
                ),
                [
                    (
                        aliases[w["id"]],
                        kinds[w["kind"]],
                        stamp(w["due"]),
                        len(w["refs"]),
                        tr("Yes", "是") if w["overdue"] else tr("No", "否"),
                    )
                    for w in work
                ],
            ),
        ],
    )
