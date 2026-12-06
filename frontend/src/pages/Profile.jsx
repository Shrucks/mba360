import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api";
import { useApp, useApi } from "../state";
import { Card, Header } from "../components/ui";

export default function Profile() {
  const { user, setUser, meta, toast } = useApp();
  const shares = useApi("/shares");
  const navigate = useNavigate();
  const [email, setEmail] = useState("");

  async function save(e) {
    e.preventDefault();
    try {
      const first = !user.interest;
      setUser(await api("/me", { method: "PUT", body: Object.fromEntries(new FormData(e.target)) }));
      toast("Profile saved");
      if (first) navigate("/");
    } catch (err) { toast(err.message, true); }
  }
  async function share(e) {
    e.preventDefault();
    try { await api("/shares", { method: "POST", body: { email } }); setEmail(""); toast("Shared"); shares.reload(); }
    catch (err) { toast(err.message, true); }
  }
  async function revoke(id) {
    await api("/shares/" + id, { method: "DELETE" });
    toast("Access revoked");
    shares.reload();
  }

  return (
    <>
      <Header title="Profile & sharing" withMonth={false}
              sub={user.interest ? "Your goals drive your recommendations." : "Step 1 · Set up: choose your career interest, goal and baseline skills."} />
      <div className="grid g2">
        <Card title="Your profile">
          <form className="form" onSubmit={save}>
            <div className="wide"><label>Name</label><input name="name" defaultValue={user.name} required /></div>
            <div className="wide"><label>Career interest</label>
              <select name="interest" defaultValue={user.interest || meta.interests[0]}>{meta.interests.map((i) => <option key={i}>{i}</option>)}</select></div>
            <div className="wide"><label>Goal</label><input name="goal" defaultValue={user.goal || ""} placeholder="e.g. Prepare for corporate finance roles" /></div>
            <div className="wide"><label>Baseline skills</label><textarea name="baseline_skills" rows={3} defaultValue={user.baseline_skills || ""} placeholder="What you already know" /></div>
            <div className="wide"><button className="btn">Save profile</button></div>
          </form>
        </Card>
        <Card title="Share with a mentor">
          <p className="muted small" style={{ marginTop: 0 }}>Mentors see your status, skill gaps and career plan — never your well-being check-ins. You can revoke access at any time.</p>
          <form className="form" style={{ gridTemplateColumns: "1fr auto" }} onSubmit={share}>
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="mentor@email" required />
            <button className="btn">Share</button>
          </form>
          <div style={{ marginTop: 14 }}>
            {shares.data?.length ? shares.data.map((s) => (
              <div className="status-row" key={s.id}>
                <div><b>{s.name}</b><div className="muted small">{s.email}</div></div>
                <button className="btn ghost sm" onClick={() => revoke(s.id)}>Revoke</button>
              </div>
            )) : <p className="muted small">Not shared with anyone.</p>}
          </div>
        </Card>
      </div>
    </>
  );
}
