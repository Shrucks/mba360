import { useState } from "react";
import { api } from "../api";
import { useApp, useApi } from "../state";
import { downloadMyExcel } from "../components/ExcelCard";
import { ActivityTable, Card, ErrorBox, Header, Loading, cap, monthLabel, today } from "../components/ui";

function ActivityForm({ initial, onSaved, onCancel }) {
  const { meta, toast } = useApp();
  const [busy, setBusy] = useState(false);
  const a = initial || {};
  async function submit(e) {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(e.target));
    body.hours = body.hours === "" ? 0 : Number(body.hours);
    setBusy(true);
    try {
      await api(a.id ? "/activities/" + a.id : "/activities", { method: a.id ? "PUT" : "POST", body });
      toast(a.id ? "Activity updated" : "Activity logged");
      e.target.reset();
      onSaved();
    } catch (err) { toast(err.message, true); }
    finally { setBusy(false); }
  }
  return (
    <form className="form" onSubmit={submit} key={a.id || "new"}>
      <div className="wide"><label>What did you do?</label><input name="title" required defaultValue={a.title} placeholder="e.g. Financial modelling module on Coursera" /></div>
      <div><label>Type</label><select name="type" defaultValue={a.type || "course"}>{meta.types.map((t) => <option key={t} value={t}>{cap(t)}</option>)}</select></div>
      <div><label>Focus area</label><select name="focus_area" defaultValue={a.focus_area || meta.focus_areas[0]}>{meta.focus_areas.map((f) => <option key={f}>{f}</option>)}</select></div>
      <div><label>Skill</label><input name="skill" list="skillList" defaultValue={a.skill || ""} placeholder="Pick or type" />
        <datalist id="skillList">{meta.skills.map((s) => <option key={s} value={s} />)}</datalist></div>
      <div><label>Status</label><select name="status" defaultValue={a.status || "completed"}><option value="completed">Completed</option><option value="in_progress">In progress</option></select></div>
      <div><label>Hours</label><input name="hours" type="number" min="0" step="0.5" defaultValue={a.hours ?? ""} /></div>
      <div><label>Date</label><input name="date" type="date" required defaultValue={a.date || today()} max={today()} /></div>
      <div className="wide" style={{ display: "flex", gap: 8 }}>
        <button className="btn" disabled={busy}>{a.id ? "Save changes" : "Add to log"}</button>
        {a.id && <button type="button" className="btn ghost" onClick={onCancel}>Cancel</button>}
      </div>
    </form>
  );
}

export default function Learning() {
  const { month, toast } = useApp();
  const list = useApi("/activities?month=" + month);
  const [editing, setEditing] = useState(null);
  if (list.error) return <ErrorBox error={list.error} />;
  if (!list.data) return <Loading />;
  const rows = list.data;

  async function remove(a) {
    if (!confirm(`Delete "${a.title}"?`)) return;
    try { await api("/activities/" + a.id, { method: "DELETE" }); toast("Deleted"); list.reload(); }
    catch (e) { toast(e.message, true); }
  }

  return (
    <>
      <Header title="Learning log" sub="Courses, projects, certificates, events and practice — everything that builds your profile. Saved entries go straight to the database and the Excel sheet.">
        <button className="btn ghost" onClick={() => downloadMyExcel(toast)}>Export to Excel</button>
      </Header>
      <div className="stack">
        <Card title={editing ? "Edit activity" : "Log an activity"}>
          <ActivityForm initial={editing} onSaved={() => { setEditing(null); list.reload(); }} onCancel={() => setEditing(null)} />
        </Card>
        <Card title={`${monthLabel(month)} · ${rows.length} activit${rows.length === 1 ? "y" : "ies"}`}>
          <ActivityTable rows={rows} onEdit={(a) => { setEditing(a); window.scrollTo({ top: 0, behavior: "smooth" }); }} onDelete={remove} />
        </Card>
      </div>
    </>
  );
}
