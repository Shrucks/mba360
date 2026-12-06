import { Link, useParams } from "react-router-dom";
import { useApp, useApi } from "../state";
import ExcelCard from "../components/ExcelCard";
import { Card, Empty, ErrorBox, Header, Loading, Pill, PlanRow, StatusRow, monthLabel } from "../components/ui";

export function MentorStudents() {
  const { data, error } = useApi("/mentor/students");
  if (error) return <ErrorBox error={error} />;
  if (!data) return <Loading />;
  return (
    <>
      <Header title="My students" sub="Students who have chosen to share their MBA360° summary with you." withMonth={false} />
      <Card>
        {data.length ? (
          <div className="table-wrap"><table>
            <thead><tr><th>Student</th><th>Interest</th><th>Learning</th><th>Career</th><th>Well-being</th><th>Readiness</th><th /></tr></thead>
            <tbody>{data.map((s) => (
              <tr key={s.id}>
                <td><b>{s.name}</b></td><td>{s.interest || "—"}</td>
                {s.status.map((x) => <td key={x.key}><Pill status={x.status} /></td>)}
                <td>{s.career_readiness}%</td>
                <td><Link className="btn ghost sm" style={{ textDecoration: "none" }} to={`/students/${s.id}`}>View</Link></td>
              </tr>
            ))}</tbody>
          </table></div>
        ) : <Empty>No students have shared with you yet.</Empty>}
      </Card>
      <div style={{ marginTop: 18 }}><ExcelCard /></div>
    </>
  );
}

export function MentorStudent() {
  const { id } = useParams();
  const { month } = useApp();
  const { data: rep, error } = useApi(`/mentor/students/${id}/report?month=${month}`);
  if (error) return <ErrorBox error={error} />;
  if (!rep) return <Loading />;
  return (
    <>
      <Header title={rep.student.name} sub={`${rep.student.interest || ""} · ${rep.student.goal || ""} · ${monthLabel(rep.month)}`}>
        <Link to="/" className="btn ghost" style={{ textDecoration: "none" }}>← All students</Link>
      </Header>
      <div className="stack">
        <div className="grid g2">
          <Card title="Status">{rep.status.map((s) => <StatusRow key={s.key} s={s} />)}</Card>
          <Card title={`Career readiness · ${rep.career_readiness}%`}>
            <p><b>Strengths:</b> {rep.strengths.join(", ") || "—"}</p>
            <p><b>Gaps:</b> {rep.gaps.map((g) => g.skill).join(", ") || "—"}</p>
          </Card>
        </div>
        <Card title="Career action plan">{rep.plan.length ? rep.plan.map((p) => <PlanRow key={p.id} p={p} />) : <Empty>No items.</Empty>}</Card>
        <div className="note">Shared with the student's consent. Well-being details stay private to the student.</div>
      </div>
    </>
  );
}
