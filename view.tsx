import {useState} from "react"
import {Context,Data,Translate,call,download,pretty} from "./client"

export function theme(tr:Translate){return {
 mark:"M3 9H25M19 3L25 9L19 15M29 23H7M13 17L7 23L13 29",
 eyebrow:tr("HANDOVER INTEGRITY","交更完整性"),title:tr("Shift continuity","交更追蹤"),review:tr("Shift history","交更歷程"),
 samples:["01 遺失的調查內容","02 責任中斷","03 完成覆核","04 接收結案覆核"]}}

function Intake({tr,data,update}:Context){
 const [due,deadline]=useState(""),[checked,confirm]=useState(false),[error,warn]=useState("")
 const [candidate,show]=useState<Data>()
 async function preview(file?:File){
  show(undefined);warn("")
  try{
   if(!file||file.size>3500000)throw Error(tr("Choose a small findings JSON.","請選擇較小的覆核 JSON。"))
   const src=(await file.text()).trim()
   const obj=JSON.stringify({case:data,due,shift:data.shifts.at(-1).id,tenant_verified:checked})
   show(await call("/from-closure",obj.slice(0,-1)+',"findings":'+src+'}'))
  }catch(e){warn(String(e))}
 }
 return <details><summary>{tr("Bring in ClosureLens review gaps","接收 ClosureLens 未通過的檢查")}</summary>
  <p>{tr("Check the case and tenant first. Failed gates will be proposed as open work at the latest shift. Existing notes stay intact.","先核對案件及租戶。未通過的檢查會列為最新一更待辦事項，原始紀錄維持不變。")}</p>
  <div className="bar"><label><input type="checkbox" checked={checked} onChange={e=>{confirm(e.target.checked);show(undefined)}}/>{tr("I verified the tenant","已核對租戶")}</label>
   <label>{tr("Due","限期")} <input aria-label="Due" placeholder="2026-12-03T08:00:00Z" value={due} onChange={e=>{deadline(e.target.value);show(undefined)}}/></label>
   <label className="file">↑ ClosureLens JSON<input aria-label="ClosureLens JSON" type="file" disabled={!checked||!due} accept=".json" onChange={e=>{void preview(e.target.files?.[0]);e.target.value=""}}/></label></div>
   {error&&<p role="alert">{error}</p>}
   {candidate&&<div className="callout">{candidate.added.join(" · ")} <button onClick={()=>update(candidate.case)}>{tr("Add review work","加入覆核工作")}</button></div>}
 </details>
}

export function Review(ctx:Context){
 const {data:c,report:r,tr,time}=ctx
 const [index,pick]=useState(c.shifts.length-1)
 const selected=c.shifts[index],rec=r.timeline[index],previous=c.shifts[index-1]
 const labels:Data={UNKNOWN_REF:tr("Unknown reference","不明引用"),NOT_AVAILABLE:tr("Evidence arrived later","證據尚未收到"),OWNER_GAP:tr("No owner","欠缺負責人"),ACK_MISSING:tr("Unacknowledged","未確認接更"),UNPROVEN:tr("Resolution lacks proof","缺乏完成證據"),OMITTED:tr("Work omitted","遺漏工作"),REF_LOST:tr("Reference dropped","缺少引用"),STALE_ITEM:tr("Previously resolved","已解決事項再次出現"),DOWNGRADE:tr("Unsupported downgrade","無理據降級"),DECISION_DRIFT:tr("Unexplained change","決定改變欠解釋"),OPEN_AT_CLOSE:tr("Open work at closure","結案時尚有待辦"),NO_CLOSURE_BASIS:tr("No closure basis","欠結案理據"),OVERDUE:tr("Overdue","逾期")}
 const severity=(s:string)=>tr(s,({low:"低",medium:"中",high:"高",critical:"極高"} as Data)[s])
 const cells:Data={lost:tr("Omitted","遺漏"),ok:tr("Listed","已記錄"),done:tr("Resolved","已完成"),no:tr("Unproven","待佐證"),past:"·"}
 function state(row:Data,k:string){return row.resolved.includes(k)?"done":row.rejected.includes(k)?"no":row.omitted.includes(k)?"lost":row.open.includes(k)?"ok":"past"}
 return <>
 <div className="between"><div><h2 className={r.hold?"warn":"good"}>{r.hold?tr("Hold for handover review","須先覆核交更"):tr("No active exceptions","目前沒有異常")}</h2>
  <code>{c.tenant} / {c.case_id} · {time(r.as_of)}</code></div>
  <button className="primary" onClick={()=>download(pretty(r.draft),"ShiftTrace-handover.json")}>{tr("Save handover draft","儲存交更草稿")} ↓</button></div>
 <div className="metrics">{[tr("Still open","待辦事項"),tr("Missing from latest shift","最新一更遺漏"),tr("Past due","逾期"),tr("Owner changes","轉交次數")].map((v,i)=><div key={v}><b>{Object.values(r.metrics)[i] as number}</b>{v}</div>)}</div>
 <div className="trace">
 <section className="plot"><h2>{tr("Commitment trail","跟進事項歷程")}</h2>
 <p>{tr("Select a shift to compare its notes and evidence with the previous handover.","選擇更次，比較上次交更紀錄及證據。")}</p>
 <div className="scroll"><table className="matrix"><thead><tr><th>{tr("Item","事項")}</th>
  {r.timeline.map((h:Data,j:number)=><th key={h.id}><button aria-pressed={j===index} onClick={()=>pick(j)}>{h.id}<span>{h.owner||"—"}</span></button></th>)}</tr></thead><tbody>
  {c.commitments.map((x:Data)=><tr key={x.id}><td><strong>{x.id}</strong><span>{x.detail}</span></td>{r.timeline.map((h:Data,j:number)=>{const t=state(h,x.id);return <td key={h.id}><button aria-label={h.id+" "+x.id+" "+cells[t]} className={t} onClick={()=>pick(j)}>{cells[t]}</button></td>})}</tr>)}
 </tbody></table></div>
 {!c.commitments.length&&<p>{tr("No commitments registered. Use the review intake below to add them.","尚未登記跟進事項。可在下方加入覆核工作。")}</p>}</section>
 <section className="plot glance"><small>{selected.id} · {time(selected.time)}</small>
 <h2>{previous?previous.id+" → ":""}{selected.id} · {severity(selected.severity)}</h2>
 {previous&&<p>{previous.note}</p>}<blockquote>{selected.note}</blockquote>
 <p>{tr("Minimum to review","待核實級別")} · {severity(rec.minimum_level)}<br/>{tr("Available references","可用引用")} · {rec.usable.join(", ")||"—"}</p>
 <div className="issues">{rec.issues.map((f:Data,i:number)=><div key={i}><strong>{labels[f.code]}</strong> {f.subject}</div>)}</div>
 {!rec.issues.length&&<strong className="good">{tr("No exceptions this shift","本更沒有異常")}</strong>}</section>
 </div>
 <h2>{tr("Carry forward","下更跟進")}</h2>
 <p>{tr("This draft keeps the earliest deadlines first. The receiving owner must confirm the handover. Raw JSON can contain sensitive information.","草稿按到期時間排列，須由接更人確認。原始 JSON 可能包含敏感資料。")}</p>
 <div className="scroll"><table><thead><tr>{[tr("Item","事項"),tr("Commitment","內容"),tr("Due","限期"),tr("Retained references","保留引用")].map(x=><th key={x}>{x}</th>)}</tr></thead><tbody>
 {r.draft.work.map((w:Data)=><tr key={w.id}><td>{w.id}</td><td>{w.detail}</td><td className={w.overdue?"bad":""}>{time(w.due)}</td><td>{w.refs.join(", ")||"—"}</td></tr>)}</tbody></table></div>
 <Intake {...ctx}/>
 </>
}
