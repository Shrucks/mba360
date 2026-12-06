import { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import InviteModal from "./InviteModal";
import { useApp } from "../state";
import { cap } from "./ui";

const STUDENT_NAV = [
  ["/", "Overview"], ["/learning", "Learning log"], ["/career", "Career roadmap"], ["/wellbeing", "Well-being"],
  ["/reports", "Reports"], ["/profile", "Profile & sharing"], ["/how", "How it works"],
];
const MENTOR_NAV = [["/", "My students"]];

export default function Layout() {
  const { user, logout, joinUrl } = useApp();
  const [invite, setInvite] = useState(false);
  const nav = user.role === "mentor" ? MENTOR_NAV : STUDENT_NAV;
  return (
    <div className="shell">
      <aside className="side">
        <div className="brand">MBA360<span>°</span></div>
        <nav className="nav">
          {nav.map(([to, label]) => (
            <NavLink key={to} to={to} end={to === "/"} className={({ isActive }) => (isActive ? "active" : "")}>
              <i className="dot" />{label}
            </NavLink>
          ))}
        </nav>
        {joinUrl && <button className="invite-btn" onClick={() => setInvite(true)}>📱 Invite audience</button>}
        <div className="foot">
          <b>{user.name}</b>{cap(user.role)}{user.interest ? " · " + user.interest : ""}<br />
          <button className="linkbtn" onClick={logout}>Sign out</button>
        </div>
      </aside>
      <main><Outlet /></main>
      {invite && <InviteModal url={joinUrl} onClose={() => setInvite(false)} />}
    </div>
  );
}
