// Thin fetch wrapper for the FastAPI back end.
let token = null;
try { token = localStorage.getItem("mba360_token"); } catch { /* storage unavailable */ }
let onUnauthorized = () => {};

export const auth = {
  get token() { return token; },
  set(t) {
    token = t;
    try { t ? localStorage.setItem("mba360_token", t) : localStorage.removeItem("mba360_token"); } catch { /* ignore */ }
  },
  onUnauthorized(fn) { onUnauthorized = fn; },
};

export async function api(path, { method = "GET", body, raw = false } = {}) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = "Bearer " + token;
  let res;
  try {
    res = await fetch("/api" + path, { method, headers, body: body !== undefined ? JSON.stringify(body) : undefined });
  } catch {
    throw new Error("Can't reach the server. Is the back end running?");
  }
  if (res.status === 401 && token) { onUnauthorized(); throw new Error("Please sign in again"); }
  if (raw) { if (!res.ok) throw new Error("Download failed"); return res; }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
  return data;
}

export async function download(path, filename) {
  const res = await api(path, { raw: true });
  const url = URL.createObjectURL(await res.blob());
  const a = Object.assign(document.createElement("a"), { href: url, download: filename });
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}
