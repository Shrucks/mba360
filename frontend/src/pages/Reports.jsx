import { useState } from "react";
import { api, download } from "../api";
import { useApp, useApi } from "../state";
import ExcelCard, { downloadMyExcel } from "../components/ExcelCard";
import { Card, Empty, ErrorBox, Header, Loading, Pill, PlanRow, StatusRow, monthLabel } from "../components/ui";

export default function Reports() {
  const { month, toast } = useApp();
  const res = useApi("/report?month=" + month);
  const [title, setTitle] = useState("");
  if (res.error) return <ErrorBox error={res.error} />;
  if (!res.data) return <Loading />;
  const rep = res.data;

  const act = (fn) => async (...args) => { try { await fn(...args); res.reload(); } catch (e) { toast(e.message, true); } };
  const toggle = act((p, done) => api("/plan/" + p.id, { method: "PUT", body: { done } }));
  const rename = act(async (p) => {
    const t = prompt("Edit action", p.title);
    if (t && t.trim()) await api("/plan/" + p.id, { method: "PUT", body: { title: t } });
  });
  const remove = act((p) => api("/plan/" + p.id, { method: "DELETE" }));
  const regenerate = act(async () => { await api("/plan/regenerate", { method: "POST", body: { month } }); toast("Suggestions refreshed"); });
  const add = act(async (e) => {
    e.preventDefault();
    await api("/plan", { method: "POST", body: { title, month } });
    setTitle("");
  });

  return (
    <>
      <Header title="Monthly development report" sub={`Reporting period: ${monthLabel(rep.month)}`}>
        <button className="btn accent" onClick={() => download("/report.pdf?month=" + month, `MBA360_report_${month}.pdf`).catch((e) => toast(e.message, true))}>Download PDF</button>
        <button className="btn ghost" onClick={() => downloadMyExcel(toast)}>Download Excel</button>
      </Header>
      <div className="stack">
        <div className="grid g2">
          <Card title="Status">{rep.status.map((s) => <StatusRow key={s.key} s={s} />)}</Card>
          <Card title="Strengths & gaps">
            <p><b>Strengths</b><br />{rep.strengths.length ? rep.strengths.map((s) => <Pill key={s} status="Good">{s}</Pill>) : <span className="muted">Not enough evidence yet</span>}</p>
            <p><b>Potential gaps</b><br />{rep.gaps.length ? rep.gaps.map((g) => <Pill key={g.skill} status="Needs attention">{g.skill}</Pill>) : <span className="muted">None — great work</span>}</p>
            <p className="muted small">Career readiness: <b>{rep.career_readiness}%</b> ({rep.readiness_change >= 0 ? "+" : ""}{rep.readiness_change} pts vs last month)</p>
          </Card>
        </div>
        <Card title={`${monthLabel(rep.month)} action plan`}
              actions={<button className="btn ghost sm no-print" onClick={regenerate} title="Refresh suggestions from your latest data">↻ Refresh suggestions</button>}>
          {rep.plan.length ? rep.plan.map((p) => <PlanRow key={p.id} p={p} onToggle={toggle} onRename={rename} onDelete={remove} />) : <Empty>No plan items.</Empty>}
          <form className="form no-print" style={{ marginTop: 12, gridTemplateColumns: "1fr auto" }} onSubmit={add}>
            <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Add your own action…" required />
            <button className="btn">Add</button>
          </form>
        </Card>
        <ExcelCard />
        <div className="note">{rep.disclaimer} Suggestions are editable — tick, rename or remove anything that doesn't fit you.</div>
      </div>
    </>
  );
}
