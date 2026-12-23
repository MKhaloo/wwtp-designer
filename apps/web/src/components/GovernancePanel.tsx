import {useState} from "react";
import {useQuery, useMutation, useQueryClient} from "@tanstack/react-query";
import {api, type Revision, type AuditEvent} from "../api";

const labels: Record<string, string> = {draft:"پیش‌نویس", in_review:"در انتظار بازبینی", approved:"تأیید شده", changes_requested:"نیازمند اصلاح"};
const eventLabels: Record<string,string> = {
  "project.created":"ایجاد پروژه", "project.basis_updated":"اصلاح مبانی", "project.flowsheet_saved":"ذخیره فلوشیت",
  "project.network_saved":"ذخیره شبکه", "project.unit_params_updated":"اصلاح پارامتر واحد",
  "design.network_run":"محاسبه شبکه", "design.plant_run":"محاسبه تصفیه‌خانه",
  "design.qto_generated":"تولید متره", "design.estimate_generated":"تولید برآورد",
  "revision.created":"ثبت نسخه", "revision.restored":"بازیابی نسخه", "revision.submitted":"ارسال برای بازبینی",
  "revision.approved":"تأیید نسخه", "revision.changes_requested":"درخواست اصلاح",
  "user.created":"ایجاد کاربر", "user.updated":"تغییر حساب", "user.password_reset":"بازنشانی رمز",
  "auth.login":"ورود موفق", "auth.password_changed":"تغییر رمز", "project.member_granted":"اعطای دسترسی",
  "project.member_removed":"لغو دسترسی"
};
const date = (s: string) => new Date(s.endsWith("Z") || /[+-]\d\d:\d\d$/.test(s) ? s : s+"Z").toLocaleString("fa-IR");
export function AuditList({projectId}: {projectId?: number}) {
  const [before,setBefore]=useState<number|undefined>();
  const q=useQuery({queryKey:["audit", projectId, before],queryFn:()=>api.auditEvents(projectId,before),retry:false});
  return <div className="gov-audit">
    <div className="gov-controls"><button onClick={()=>q.refetch()}>به‌روزرسانی</button>{before && <button onClick={()=>setBefore(undefined)}>آخرین رویدادها</button>}</div>
    {q.isLoading ? <p>در حال دریافت رویدادها…</p> : q.isError ? <p role="alert" className="field-error">{(q.error as Error).message}</p> : !q.data?.length ? <p className="muted">هنوز رویدادی ثبت نشده است.</p> : <div className="gov-table"><table><thead><tr><th>عملیات</th><th>کاربر</th><th>زمان</th><th>جزئیات</th></tr></thead><tbody>{q.data.map((e:AuditEvent)=><tr key={e.id}><td>{eventLabels[e.action] || e.action}{projectId==null && e.project_id && <small> · پروژه #{e.project_id}</small>}</td><td>{e.actor}</td><td>{date(e.created_at)}</td><td><code dir="ltr">{JSON.stringify(e.details)}</code></td></tr>)}</tbody></table></div>}
    {(q.data?.length ?? 0) === 100 && <button onClick={()=>setBefore(q.data![q.data!.length-1].id)}>رویدادهای قدیمی‌تر</button>}
  </div>;
}
type Props = {projectId:number; canEdit:boolean; isAdmin:boolean; dirty:boolean; onClose:()=>void; onRestore:()=>void};
export default function GovernancePanel({projectId,canEdit,isAdmin,dirty,onClose,onRestore}:Props) {
  const qc=useQueryClient();
  const [tab,setTab]=useState<"versions"|"audit">("versions");
  const [title,setTitle]=useState("");
  const [before,setBefore]=useState<number|undefined>();
  const [selected,setSelected]=useState<number|null>(null);
  const [note,setNote]=useState("");
  const [confirmRestore,setConfirmRestore]=useState<number|null>(null);
  const q=useQuery({queryKey:["revisions",projectId,before],queryFn:()=>api.revisions(projectId,before),retry:false});
  const detail=useQuery({queryKey:["revision",projectId,selected],queryFn:()=>api.revision(projectId,selected!),enabled:selected!==null,retry:false});
  const action=useMutation({
    mutationFn: async (operation:{kind:"create"|"restore"|"submit"|"approved"|"changes_requested"; id?:number})=>{
      if(operation.kind==="create")return api.createRevision(projectId,title.trim());
      if(operation.kind==="restore")return api.restoreRevision(projectId,operation.id!);
      if(operation.kind==="submit")return api.submitRevision(projectId,operation.id!);
      return api.reviewRevision(projectId,operation.id!,operation.kind,note.trim());
    },
    onSuccess:async (_,operation)=>{
      setTitle("");setNote("");setConfirmRestore(null);
      await Promise.all([qc.invalidateQueries({queryKey:["revisions",projectId]}),qc.invalidateQueries({queryKey:["revision",projectId]}),qc.invalidateQueries({queryKey:["audit"]})]);
      if(operation.kind==="restore")onRestore();
    }
  });
  const r=detail.data;
  function download(r:Revision) {
    const url=URL.createObjectURL(new Blob([JSON.stringify(r.snapshot,null,2)],{type:"application/json"}));
    const a=document.createElement("a"); a.href=url;a.download="project-"+projectId+"-revision-"+r.id+".json";a.click();URL.revokeObjectURL(url);
  }
  return <div className="basis-backdrop" role="presentation"><section className="basis-panel governance-panel" role="dialog" aria-modal="true" aria-labelledby="governance-title">
    <header className="basis-head"><div><span className="eyebrow">DESIGN GOVERNANCE</span><h2 id="governance-title">نسخه‌ها و بازبینی مهندسی</h2><p>نسخه‌های ثبت‌شده شامل مبانی، فلوشیت و شبکه‌اند؛ تأیید نسخه به معنی تأیید خودکار محاسبات یا انطباق قانونی نیست.</p></div><button className="ghost-btn" onClick={onClose}>✕</button></header>
    <div className="tabs"><button className={tab==="versions"?"active":""} onClick={()=>setTab("versions")}>تاریخچه نسخه‌ها</button><button className={tab==="audit"?"active":""} onClick={()=>setTab("audit")}>رویدادهای پروژه</button></div>
    {tab==="audit" ? <AuditList projectId={projectId}/> : <>
      {dirty && <p className="field-error">ابتدا تغییرات ذخیره‌نشده را ثبت کنید. عملیات نسخه‌برداری و بازیابی تا آن زمان غیرفعال است.</p>}
      {canEdit && <form className="gov-create" onSubmit={e=>{e.preventDefault();action.mutate({kind:"create"});}}><label>عنوان نسخه<input value={title} maxLength={200} onChange={e=>setTitle(e.target.value)} placeholder="مثلاً طرح پایه — آماده بازبینی" required/></label><button type="submit" className="primary" disabled={!title.trim()||dirty||action.isPending}>ثبت نسخه جدید</button></form>}
      {action.isError && <p role="alert" className="field-error">{(action.error as Error).message}</p>}
      {action.isSuccess && <p className="admin-notice" role="status">عملیات با موفقیت ثبت شد.</p>}
      <div className="gov-columns"><div className="gov-list">
        {q.isLoading ? <p>در حال بارگذاری…</p> : q.isError ? <p className="field-error">{(q.error as Error).message}</p> : !q.data?.length ? <p className="muted">هنوز نسخه‌ای ثبت نشده است.</p> : q.data.map(v=><button key={v.id} className={"gov-version "+(selected===v.id?"selected":"")} onClick={()=>{setSelected(v.id);setNote("");setConfirmRestore(null);}}><strong>#{v.id} · {v.title}</strong><span>{labels[v.status]} {v.is_current?" · مطابق وضعیت جاری":""}</span><small>{v.actor} · {date(v.created_at)}</small></button>)}
        <div className="gov-controls">{before && <button onClick={()=>setBefore(undefined)}>آخرین نسخه‌ها</button>}{q.data?.length===50 && <button onClick={()=>setBefore(q.data![49].id)}>نسخه‌های قدیمی‌تر</button>}</div>
      </div><div className="gov-detail">
        {detail.isError ? <p className="field-error">{(detail.error as Error).message}</p> : selected===null ? <p className="muted">برای مشاهده جزئیات، یک نسخه انتخاب کنید.</p> : !r ? <p>در حال دریافت نسخه…</p> : <>
          <span className="eyebrow">REVISION #{r.id}</span><h3>{r.title}</h3><p>{labels[r.status]} · {r.is_current?"مطابق وضعیت جاری":"نسخه تاریخی"}</p>
          <p className="muted">اثر انگشت محتوا: <code dir="ltr">{r.content_hash.slice(0,16)}…</code></p>
          {r.source_revision_id && <p>مرتبط با نسخه #{r.source_revision_id}</p>}
          {r.reviewer && <p>بازبین: {r.reviewer} · {r.review_note}</p>}
          <div className="gov-controls"><button onClick={()=>download(r)}>دریافت داده نسخه (JSON)</button>{canEdit && r.status==="draft" && <button className="primary" disabled={action.isPending} onClick={()=>action.mutate({kind:"submit",id:r.id})}>ارسال برای بازبینی</button>}</div>
          <details><summary>مشاهده مبانی و داده‌های طراحی</summary><pre dir="ltr">{JSON.stringify(r.snapshot,null,2)}</pre></details>
          {isAdmin && r.status==="in_review" && <div className="gov-decision"><label>نظر بازبین<textarea value={note} onChange={e=>setNote(e.target.value)} maxLength={4000}/></label><p className="muted">مدیر دیگری غیر از سازنده و ارسال‌کننده باید تصمیم بگیرد.</p><div className="gov-controls"><button className="primary" disabled={note.trim().length<3||action.isPending} onClick={()=>action.mutate({kind:"approved",id:r.id})}>تأیید نسخه</button><button disabled={note.trim().length<3||action.isPending} onClick={()=>action.mutate({kind:"changes_requested",id:r.id})}>درخواست اصلاح</button></div></div>}
          {canEdit && <div className="gov-restore"><button disabled={dirty||action.isPending} onClick={()=>setConfirmRestore(r.id)}>بازیابی این نسخه</button>{confirmRestore===r.id && <div><p>وضعیت جاری ابتدا پشتیبان‌گیری می‌شود. نتایج قدیمی به تاریخچه منتقل می‌شوند و طراحی باید دوباره محاسبه شود.</p><button className="primary" disabled={dirty||action.isPending} onClick={()=>action.mutate({kind:"restore",id:r.id})}>تأیید بازیابی</button> <button onClick={()=>setConfirmRestore(null)}>انصراف</button></div>}</div>}
        </>}
      </div></div>
    </>}
  </section></div>;
}
