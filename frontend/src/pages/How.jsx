import { Fragment } from "react";
import { Link } from "react-router-dom";
import { useApp, useApi } from "../state";
import ExcelCard from "../components/ExcelCard";
import { ErrorBox, Header, Loading, Pill, cap } from "../components/ui";

export default function How() {
  const { month } = useApp();
  const { data: d, error } = useApi("/mis?month=" + month);
  if (error) return <ErrorBox error={error} />;
  if (!d) return <Loading />;
  const w = d.processing.weights;
  const ch = d.decision.readiness_change;
  const stages = [
    ["Input", "Student-entered data", <>
      <div className="big">{d.input.activities}</div> activities logged<br />
      <div className="big">{d.input.checkins}</div> well-being check-ins<br />
      <span className="muted small">Last entry: {d.input.last_entry || "—"}</span></>, "/learning", "Log something"],
    ["Processing", "Categorise · validate · calculate", <>
      <div className="big">{d.processing.rules}</div> skill rules for <b>{d.processing.interest || "—"}</b><br />
      <span className="muted small">Evidence points: course/project/certificate {w.course}, event/practice {w.event}. A skill is covered at {d.processing.covered_score}+.</span></>, "/career", "See the rules"],
    ["Database", d.database.engine, <>
      <table className="mini"><tbody>{Object.entries(d.database.tables).map(([k, v]) => <tr key={k}><td>{cap(k)}</td><td><b>{v}</b></td></tr>)}</tbody></table>
      <span className="muted small">Mirrored live to <b>Excel</b> (exports/MBA360_Live_Data.xlsx)</span></>, null, null],
    ["Output", "Dashboards · report · skill gaps", <>
      <div className="big">{d.output.readiness}%</div> career readiness, {d.output.gaps} gaps<br />
      {d.output.status.map((s) => <div key={s.key} style={{ marginTop: 6 }}><Pill status={s.status} /> <span className="small">{s.label}</span></div>)}</>, "/reports", "Open report"],
    ["Decision & feedback", "Plan · act · review next month", <>
      <div className="big">{d.decision.plan_done}/{d.decision.plan_total}</div> actions done this month<br />
      <span className="small">Last month: {d.decision.prev_done}/{d.decision.prev_total} done</span><br />
      <span className={"small " + (ch >= 0 ? "up" : "down")}><b>{ch >= 0 ? "+" : ""}{ch} pts</b> readiness vs last month</span></>, "/reports", "Update plan"],
  ];
  return (
    <>
      <Header title="How MBA360° works" sub="The classic information-system cycle, running live on your own data." />
      <div className="cycle">
        {stages.map(([t, sub, body, href, cta], i) => (
          <Fragment key={t}>
            <div className="card stage">
              <div className="step">{i + 1}</div>
              <h2>{t}</h2>
              <p className="muted small" style={{ margin: "-8px 0 12px" }}>{sub}</p>
              <div>{body}</div>
              {href && <Link to={href} className="btn ghost sm" style={{ textDecoration: "none", display: "inline-block", marginTop: 12 }}>{cta} →</Link>}
            </div>
            {i < stages.length - 1 && <div className="arrow" aria-hidden="true">→</div>}
          </Fragment>
        ))}
      </div>
      <div style={{ marginTop: 18 }}><ExcelCard /></div>
      <div className="card loop"><b>↻ Feedback loop</b>&nbsp; Next month's activities update the database, the rules re-run, and the plan refreshes — the student moves from recording what happened to planning what should happen next.</div>
    </>
  );
}
