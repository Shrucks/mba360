import { useEffect } from "react";

/** Full-screen QR code so the audience can open the site on their own phones. */
export default function InviteModal({ url, onClose }) {
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  return (
    <div className="modal-backdrop" onClick={onClose} role="dialog" aria-modal="true" aria-label="Invite audience">
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <h2>Join MBA360° live</h2>
        <p className="muted">Scan with your phone camera (same Wi-Fi), then <b>Register</b> to create your own profile.</p>
        <img src="/api/join/qr.svg" alt={"QR code for " + url} className="qr" />
        <div className="join-url">{url}</div>
        <p className="muted small">Everything you save appears live in the presenter's Excel sheet.</p>
        <button className="btn" onClick={onClose}>Close</button>
      </div>
    </div>
  );
}
