import { useState } from "react";
import { api, download } from "../api";
import { useApp, useApi } from "../state";

export function downloadMyExcel(toast) {
  return download("/excel/my-data.xlsx", `MBA360_my_data_${new Date().toLocaleDateString("en-CA")}.xlsx`)
    .catch((e) => toast(e.message, true));
}

/** Shows the live Excel workbook the back end keeps in sync with the database. */
export default function ExcelCard() {
  const { toast, user } = useApp();
  const status = useApi("/excel/status");
  const [busy, setBusy] = useState(false);
  const s = status.data;
  const when = s?.at ? new Date(s.at).toLocaleString("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", second: "2-digit" }) : "—";

  async function openExcel() {
    try { await api("/excel/open", { method: "POST" }); toast("Opening the workbook in Excel…"); setTimeout(status.reload, 4000); }
    catch (e) { toast(e.message, true); }
  }

  async function syncNow() {
    setBusy(true);
    try { await api("/excel/sync", { method: "POST" }); status.reload(); toast("Excel workbook updated"); }
    catch (e) { toast(e.message, true); }
    finally { setBusy(false); }
  }

  return (
    <div className="card excel">
      <div className="excel-icon" aria-hidden="true">X</div>
      <div className="grow">
        <h2 style={{ margin: "0 0 4px" }}>Live Excel sync{" "}
          {s?.excel_open
            ? <span className="pill Good">● LIVE in Excel</span>
            : <span className="pill Beginner">File mode</span>}
        </h2>
        <p className="muted small" style={{ margin: 0 }}>
          Every entry you save is written to PostgreSQL <b>and</b> to the Excel workbook <code>{s?.file || "exports/MBA360_Live_Data.xlsx"}</code>
          {s?.excel_open ? " — it's open in Excel, so new rows appear there instantly and get highlighted." : ". Open it in Excel to watch rows arrive live."}
          {" "}Last synced: <b>{when}</b>{s?.rows ? ` · ${s.rows} rows across 7 sheets` : ""}.
          {s?.error && <span className="down"> Last sync failed: {s.error}</span>}
        </p>
      </div>
      <div className="excel-actions no-print">
        {user.role === "student" && <button className="btn accent sm" onClick={() => downloadMyExcel(toast)}>Download my data (.xlsx)</button>}
        {!s?.excel_open && <button className="btn ghost sm" onClick={openExcel}>Open in Excel</button>}
        <button className="btn ghost sm" onClick={syncNow} disabled={busy}>{busy ? "Syncing…" : "↻ Sync now"}</button>
      </div>
    </div>
  );
}
