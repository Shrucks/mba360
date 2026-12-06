import { Chart } from "react-chartjs-2";
import { Link } from "react-router-dom";
import { useApp, useApi } from "../state";
import { ActivityTable, Card, Change, Empty, ErrorBox, Header, Loading, Pill, Ring, Tile, monthLabel, shortMonth } from "../components/ui";

export default function Overview() {
  const { user, month } = useApp();
  const dash = useApi("/dashboard?month=" + month);
  const trend = useApi("/trend?month=" + month);
  if (dash.error) return <ErrorBox error={dash.error} />;
  if (!dash.data) return <Loading />;
  const d = dash.data;
  const m = d.metrics;
  const hour = new Date().getHours();
  const greet = hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";
  const pad = (n) => String(n).padStart(2, "0");

  return (
    <>
      <Header title={`${greet}, ${user.name.split(" ")[0]} 👋`} sub={`Your growth snapshot · ${monthLabel(d.month)}`} />
      <div className="stack">
        <div className="grid g4">
          <Tile value={pad(m.learning_activities)} label="Learning activities" />
          <Tile value={pad(m.skills_developing)} label="Skills developing" />
          <Tile value={pad(m.career_actions)} label="Career actions" />
          <Tile value={pad(m.wellness_checkins)} label="Wellness check-ins" />
        </div>
        <div className="grid g2">
          <Card title="Learning progress by focus area">
            {d.area_progress.map((a) => (
              <div className="area-row" key={a.area}><span>{a.area}</span><div className="bar"><i style={{ width: a.percent + "%" }} /></div><b>{a.percent}%</b></div>
            ))}
            <p className="muted small">Based on completed activities (course/project/certificate = 2 pts, event/practice = 1 pt; 8 pts = 100%).</p>
          </Card>
          <Card title="Next best actions">
            {d.next_actions.length ? (
              <ul className="actions">
                {d.next_actions.map((a, i) => (
                  <li key={a.id}><span className="num">{i + 1}</span><div><b>{a.title}</b><div className="muted small">{a.reason}</div></div></li>
                ))}
              </ul>
            ) : <Empty>All actions done for this month 🎉</Empty>}
            <Link to="/reports" className="btn ghost sm" style={{ display: "inline-block", marginTop: 10, textDecoration: "none" }}>Open full plan</Link>
          </Card>
        </div>
        <div className="grid g3">
          {d.status.map((s) => (
            <Card key={s.key}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}><h2 style={{ margin: 0 }}>{s.label}</h2><Pill status={s.status} /></div>
              <p className="muted small" style={{ margin: "10px 0 0" }}>{s.detail}</p>
            </Card>
          ))}
        </div>
        <div className="grid g2">
          <Card title="Month-over-month growth">
            <div className="chart-box">
              {trend.data && (
                <Chart type="bar" data={{
                  labels: trend.data.map((t) => shortMonth(t.month)),
                  datasets: [
                    { type: "line", label: "Career readiness (%)", data: trend.data.map((t) => t.readiness), borderColor: "#1b2a4a", backgroundColor: "#1b2a4a", tension: 0.3, yAxisID: "y" },
                    { type: "bar", label: "Learning hours", data: trend.data.map((t) => t.hours), backgroundColor: "rgba(232,163,61,.55)", borderRadius: 6, yAxisID: "y1" },
                  ],
                }} options={{
                  maintainAspectRatio: false, plugins: { legend: { position: "bottom" } },
                  scales: { y: { beginAtZero: true, max: 100, title: { display: true, text: "Readiness %" } },
                            y1: { beginAtZero: true, position: "right", grid: { drawOnChartArea: false }, title: { display: true, text: "Hours" } } },
                }} />
              )}
            </div>
          </Card>
          <div className="card readiness">
            <Ring pct={d.career_readiness} />
            <div>
              <h2 style={{ margin: "0 0 6px" }}>Career readiness</h2>
              <p style={{ margin: 0 }}><Change value={d.readiness_change} /></p>
              <p className="muted small" style={{ margin: "6px 0 0" }}>{d.strengths.length} strengths · {d.gaps.length} gaps to close · <Link to="/career">See roadmap</Link></p>
            </div>
          </div>
        </div>
        <Card title="Recent activity"><ActivityTable rows={d.recent_activities} /></Card>
      </div>
    </>
  );
}
