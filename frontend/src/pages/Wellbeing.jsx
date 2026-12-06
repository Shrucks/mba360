import { useState } from "react";
import { Chart } from "react-chartjs-2";
import { api } from "../api";
import { useApp, useApi } from "../state";
import { Card, Empty, ErrorBox, Header, Loading, Tile, today } from "../components/ui";

export default function Wellbeing() {
  const { month, toast } = useApp();
  const res = useApi("/checkins?month=" + month);
  const [busy, setBusy] = useState(false);
  if (res.error) return <ErrorBox error={res.error} />;
  if (!res.data) return <Loading />;
  const { checkins, stats } = res.data;
  const f1 = (v, unit = "") => (v == null ? "—" : (+v).toFixed(1) + unit);

  async function submit(e) {
    e.preventDefault();
    const raw = Object.fromEntries(new FormData(e.target));
    const body = { date: raw.date, note: raw.note || null };
    for (const k of ["sleep_hours", "exercise_minutes", "stress", "mood"]) body[k] = raw[k] === "" ? null : Number(raw[k]);
    setBusy(true);
    try { await api("/checkins", { method: "POST", body }); toast("Check-in saved"); e.target.reset(); res.reload(); }
    catch (err) { toast(err.message, true); }
    finally { setBusy(false); }
  }
  async function remove(c) {
    if (!confirm("Delete this check-in?")) return;
    await api("/checkins/" + c.id, { method: "DELETE" });
    res.reload();
  }
  const scale = [1, 2, 3, 4, 5];

  return (
    <>
      <Header title="Well-being" sub="Quick check-ins on sleep, activity and stress — sustainable performance, not an afterthought." />
      <div className="stack">
        <div className="grid g4">
          <Tile value={stats.count} label="Check-ins" />
          <Tile value={f1(stats.avg_sleep, " h")} label="Avg sleep" />
          <Tile value={f1(stats.avg_stress)} label="Avg stress (1–5)" />
          <Tile value={Math.round(stats.exercise_per_week) + " min"} label="Exercise / week" />
        </div>
        <div className="grid g2">
          <Card title="Trend">
            <div className="chart-box">
              {checkins.length ? (
                <Chart type="bar" data={{
                  labels: checkins.map((c) => c.date.slice(5)),
                  datasets: [
                    { type: "line", label: "Sleep (h)", data: checkins.map((c) => c.sleep_hours), borderColor: "#1b2a4a", backgroundColor: "#1b2a4a", tension: 0.3, yAxisID: "y" },
                    { type: "line", label: "Stress (1–5)", data: checkins.map((c) => c.stress), borderColor: "#c0392b", backgroundColor: "#c0392b", tension: 0.3, yAxisID: "y" },
                    { type: "bar", label: "Exercise (min)", data: checkins.map((c) => c.exercise_minutes), backgroundColor: "rgba(232,163,61,.45)", borderRadius: 4, yAxisID: "y1" },
                  ],
                }} options={{ maintainAspectRatio: false, plugins: { legend: { position: "bottom" } },
                  scales: { y: { beginAtZero: true, suggestedMax: 9 }, y1: { beginAtZero: true, position: "right", grid: { drawOnChartArea: false } } } }} />
              ) : <Empty>Add check-ins to see your trend.</Empty>}
            </div>
          </Card>
          <Card title="New check-in">
            <form className="form" onSubmit={submit}>
              <div><label>Date</label><input type="date" name="date" defaultValue={today()} max={today()} required /></div>
              <div><label>Sleep (hours)</label><input type="number" name="sleep_hours" min="0" max="24" step="0.5" required /></div>
              <div><label>Exercise (min)</label><input type="number" name="exercise_minutes" min="0" max="600" defaultValue="0" /></div>
              <div><label>Stress (1 low – 5 high)</label><select name="stress" defaultValue="3">{scale.map((n) => <option key={n}>{n}</option>)}</select></div>
              <div><label>Mood (1 low – 5 great)</label><select name="mood" defaultValue="3">{scale.map((n) => <option key={n}>{n}</option>)}</select></div>
              <div className="wide"><label>Note (optional)</label><input name="note" /></div>
              <div className="wide"><button className="btn" disabled={busy}>Save check-in</button></div>
            </form>
          </Card>
        </div>
        <Card title="Check-ins this month">
          {checkins.length ? (
            <div className="table-wrap"><table>
              <thead><tr><th>Date</th><th>Sleep</th><th>Exercise</th><th>Stress</th><th>Mood</th><th>Note</th><th /></tr></thead>
              <tbody>{[...checkins].reverse().map((c) => (
                <tr key={c.id}><td>{c.date}</td><td>{c.sleep_hours ?? "—"} h</td><td>{c.exercise_minutes ?? 0} min</td><td>{c.stress ?? "—"}</td><td>{c.mood ?? "—"}</td>
                  <td className="small muted">{c.note}</td><td><button className="icon-btn" title="Delete" onClick={() => remove(c)}>✕</button></td></tr>
              ))}</tbody>
            </table></div>
          ) : <Empty>No check-ins yet this month.</Empty>}
        </Card>
        <div className="note">Well-being tracking is for self-reflection and is <b>not a medical diagnosis</b>. Your check-ins are never shown to mentors — they only see an overall status. If you are struggling, please reach out to campus counselling.</div>
      </div>
    </>
  );
}
