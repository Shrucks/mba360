import { useState } from "react";
import { api } from "../api";
import { useApp } from "../state";

// Demo shortcuts only on the presenter's own machine - audience members register their own accounts.
const isPresenterMachine = ["localhost", "127.0.0.1", "[::1]"].includes(window.location.hostname);
const DEMO = { student: ["demo@mba360.test", "demo1234"], mentor: ["mentor@mba360.test", "mentor1234"] };

export default function Login() {
  const { meta, signIn, joinUrl } = useApp();
  const [mode, setMode] = useState("login");
  const [role, setRole] = useState("student");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(body, path = mode) {
    setBusy(true);
    setError("");
    try { signIn(await api("/auth/" + path, { method: "POST", body })); }
    catch (e) { setError(e.message); }
    finally { setBusy(false); }
  }

  const onSubmit = (e) => {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(e.target));
    if (mode === "register" && body.role === "mentor") { delete body.interest; delete body.goal; }
    submit(body);
  };

  return (
    <div className="auth">
      <section className="hero">
        <h1>MBA360<span>°</span></h1>
        <p>Your MBA. Your Growth. Your Future. One connected view of your learning, career readiness and well-being — and a plan for what to do next.</p>
        <div className="pillars"><span>LEARN</span><span>PREPARE</span><span>THRIVE</span></div>
        {joinUrl && (
          <div className="hero-join">
            <img src="/api/join/qr.svg" alt="QR code to join" />
            <div><b>Join live on your phone</b><br />Scan, or open <span className="mono">{joinUrl}</span><br />on the same Wi-Fi, then Register.</div>
          </div>
        )}
      </section>
      <section className="panel">
        <form onSubmit={onSubmit} key={mode}>
          <h2>{mode === "login" ? "Welcome back" : "Create your account"}</h2>
          <div className="tabs">
            <button type="button" className={mode === "login" ? "on" : ""} onClick={() => setMode("login")}>Sign in</button>
            <button type="button" className={mode === "register" ? "on" : ""} onClick={() => setMode("register")}>Register</button>
          </div>
          {mode === "register" && (
            <>
              <div><label>Full name</label><input name="name" required /></div>
              <div><label>I am a</label>
                <select name="role" value={role} onChange={(e) => setRole(e.target.value)}>
                  <option value="student">Student</option><option value="mentor">Mentor / faculty</option>
                </select></div>
              {role === "student" && (
                <>
                  <div><label>Career interest</label><select name="interest">{meta.interests.map((i) => <option key={i}>{i}</option>)}</select></div>
                  <div><label>Goal</label><input name="goal" placeholder="e.g. Prepare for corporate finance roles" /></div>
                </>
              )}
            </>
          )}
          <div><label>Email</label><input name="email" type="email" autoComplete="email" required /></div>
          <div><label>Password</label><input name="password" type="password" minLength={6} required
                autoComplete={mode === "login" ? "current-password" : "new-password"} /></div>
          <div className="err">{error}</div>
          <button className="btn" disabled={busy}>{busy ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}</button>
          {mode === "login" && !isPresenterMachine && joinUrl && (
            <div className="demo">New here? Click <b>Register</b> above to create your own profile — your entries appear live in the presenter's Excel sheet.</div>
          )}
          {mode === "login" && isPresenterMachine && (
            <div className="demo">
              <div style={{ marginBottom: 8 }}>Try the demo:</div>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                {Object.entries(DEMO).map(([k, [email, password]]) => (
                  <button key={k} type="button" className="btn ghost sm" disabled={busy}
                          onClick={() => submit({ email, password }, "login")}>Demo {k}</button>
                ))}
              </div>
            </div>
          )}
        </form>
      </section>
    </div>
  );
}
