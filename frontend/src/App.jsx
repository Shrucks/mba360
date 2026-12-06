import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import Layout from "./components/Layout";
import { useApp } from "./state";
import Career from "./pages/Career";
import How from "./pages/How";
import Learning from "./pages/Learning";
import Login from "./pages/Login";
import { MentorStudent, MentorStudents } from "./pages/Mentor";
import Overview from "./pages/Overview";
import Profile from "./pages/Profile";
import Reports from "./pages/Reports";
import Wellbeing from "./pages/Wellbeing";

function StudentGate({ children }) {
  const { user } = useApp();
  const { pathname } = useLocation();
  // Set-up step: a student must choose a career interest first.
  if (!user.interest && pathname !== "/profile") return <Navigate to="/profile" replace />;
  return children;
}

export default function App() {
  const { user, ready, meta } = useApp();
  if (!ready) return <p className="muted" style={{ padding: 40 }}>Loading MBA360°…</p>;
  if (!meta) return <p style={{ padding: 40 }}>Can't reach the MBA360 API. Start the back end and refresh.</p>;
  if (!user) return <Login />;

  if (user.role === "mentor") {
    return (
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<MentorStudents />} />
          <Route path="students/:id" element={<MentorStudent />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    );
  }
  return (
    <StudentGate>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Overview />} />
          <Route path="learning" element={<Learning />} />
          <Route path="career" element={<Career />} />
          <Route path="wellbeing" element={<Wellbeing />} />
          <Route path="reports" element={<Reports />} />
          <Route path="profile" element={<Profile />} />
          <Route path="how" element={<How />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </StudentGate>
  );
}
