import { Bar } from "react-chartjs-2";
import { Link } from "react-router-dom";
import { useApp, useApi } from "../state";
import { Card, ErrorBox, Header, Loading, Pill, Ring } from "../components/ui";

export default function Career() {
  const { month } = useApp();
  const { data: r, error } = useApi("/roadmap?month=" + month);
  if (error) return <ErrorBox error={error} />;
  if (!r) return <Loading />;
  return (
    <>
      <Header title="Career roadmap" sub={`Skills a ${r.interest} career needs, compared with the evidence you have logged.`} />
      <div className="stack">
        <div className="grid g2">
          <div className="card readiness">
            <Ring pct={r.readiness} />
            <div>
              <h2 style={{ margin: "0 0 6px" }}>Career readiness <Pill status={r.status} /></h2>
              <p className="muted" style={{ margin: 0 }}>{r.detail}</p>
              <p className="small muted" style={{ margin: "6px 0 0" }}>A skill counts as covered at 2+ evidence points (e.g. one completed course or project).</p>
            </div>
          </div>
          <Card title="Skill evidence">
            <div className="chart-box">
              <Bar data={{ labels: r.skills.map((s) => s.skill),
                datasets: [{ data: r.skills.map((s) => s.score), backgroundColor: r.skills.map((s) => (s.covered ? "#2e7d4f" : "#e8a33d")), borderRadius: 6 }] }}
                options={{ indexAxis: "y", maintainAspectRatio: false, plugins: { legend: { display: false } },
                  scales: { x: { beginAtZero: true, suggestedMax: 4, title: { display: true, text: "Evidence points" } } } }} />
            </div>
          </Card>
        </div>
        <Card title="Skill gap view">
          <div className="table-wrap">
            <table>
              <thead><tr><th>Priority</th><th>Skill</th><th>Area</th><th>Level</th><th>Suggested next step</th></tr></thead>
              <tbody>
                {r.skills.map((s) => (
                  <tr key={s.skill}>
                    <td>{s.priority}</td><td><b>{s.skill}</b></td><td>{s.area}</td><td><Pill status={s.level} /></td>
                    <td>{s.covered ? <span className="muted">✓ Covered — keep building</span> : s.action}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
        <div className="note">These are transparent rules, not a black box: each career interest lists its priority skills and the action suggested when evidence is missing. Change your interest under <Link to="/profile">Profile</Link>.</div>
      </div>
    </>
  );
}
