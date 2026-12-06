import { useApp } from "../state";

export const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1).replace("_", " ") : "");
export const today = () => new Date().toLocaleDateString("en-CA");
export const monthLabel = (m) => new Date(m + "-01T00:00").toLocaleDateString("en-GB", { month: "long", year: "numeric" });
export const shortMonth = (m) => new Date(m + "-01T00:00").toLocaleDateString("en-GB", { month: "short" });

export function Pill({ status, children }) {
  return <span className={"pill " + status}>{children ?? status}</span>;
}

export function MonthPicker() {
  const { month, setMonth, meta } = useApp();
  return (
    <input type="month" value={month} max={meta.current_month} style={{ width: "auto" }} aria-label="Month"
           onChange={(e) => e.target.value && setMonth(e.target.value)} />
  );
}

export function Header({ title, sub, withMonth = true, children }) {
  return (
    <div className="top">
      <div><h1>{title}</h1>{sub && <p>{sub}</p>}</div>
      <div className="no-print" style={{ display: "flex", gap: 10, alignItems: "center" }}>
        {children}
        {withMonth && <MonthPicker />}
      </div>
    </div>
  );
}

export function Card({ title, children, className = "", style, actions }) {
  return (
    <div className={"card " + className} style={style}>
      {(title || actions) && (
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, flexWrap: "wrap", marginBottom: 14 }}>
          {title && <h2 style={{ margin: 0 }}>{title}</h2>}
          {actions}
        </div>
      )}
      {children}
    </div>
  );
}

export function Tile({ value, label }) {
  return <div className="card tile"><div className="num">{value}</div><div className="lbl">{label}</div></div>;
}

export function Ring({ pct }) {
  return <div className="ring" style={{ "--p": pct }}><span>{pct}%</span></div>;
}

export function Change({ value, suffix = " pts vs last month" }) {
  const cls = value > 0 ? "up" : value < 0 ? "down" : "muted";
  return <span className={cls}><b>{value > 0 ? "▲ +" : value < 0 ? "▼ " : ""}{value}</b>{suffix}</span>;
}

export function Loading() { return <p className="muted">Loading…</p>; }

export function ErrorBox({ error }) { return <div className="card empty">{error.message}</div>; }

export function Empty({ children }) { return <p className="empty">{children}</p>; }

export function StatusRow({ s }) {
  return (
    <div className="status-row">
      <div><b>{s.label}</b><div className="muted small">{s.detail}</div></div>
      <Pill status={s.status} />
    </div>
  );
}

export function ActivityTable({ rows, onEdit, onDelete }) {
  if (!rows.length) return <Empty>Nothing logged for this month yet.</Empty>;
  const editable = !!onEdit;
  return (
    <div className="table-wrap">
      <table>
        <thead><tr><th>Date</th><th>Activity</th><th>Type</th><th>Skill</th><th>Status</th><th>Hours</th>{editable && <th />}</tr></thead>
        <tbody>
          {rows.map((a) => (
            <tr key={a.id}>
              <td className="small">{a.date}</td>
              <td><b>{a.title}</b><div className="muted small">{a.focus_area}</div></td>
              <td>{cap(a.type)}</td>
              <td>{a.skill || "—"}</td>
              <td>{a.status === "completed" ? <Pill status="Good">Completed</Pill> : <Pill status="In progress" />}</td>
              <td>{a.hours || 0}</td>
              {editable && (
                <td style={{ whiteSpace: "nowrap" }}>
                  <button className="icon-btn" title="Edit" onClick={() => onEdit(a)}>✎</button>
                  <button className="icon-btn" title="Delete" onClick={() => onDelete(a)}>✕</button>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function PlanRow({ p, onToggle, onRename, onDelete }) {
  const readonly = !onToggle;
  return (
    <div className={"plan-item" + (p.done ? " done" : "")}>
      {readonly ? <span>{p.done ? "✓" : "○"}</span>
        : <input type="checkbox" checked={p.done} onChange={(e) => onToggle(p, e.target.checked)} aria-label="Mark done" />}
      <div className="grow">
        <span className="t"><b>{p.title}</b></span><span className="tag">{p.category}</span>
        <div className="muted small">{p.reason}</div>
      </div>
      {!readonly && (
        <>
          <button className="icon-btn no-print" title="Edit" onClick={() => onRename(p)}>✎</button>
          <button className="icon-btn no-print" title="Remove" onClick={() => onDelete(p)}>✕</button>
        </>
      )}
    </div>
  );
}
