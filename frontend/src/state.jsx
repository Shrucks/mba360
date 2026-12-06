import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { api, auth } from "./api";

const AppContext = createContext(null);
export const useApp = () => useContext(AppContext);

export function AppProvider({ children }) {
  const [user, setUser] = useState(null);
  const [meta, setMeta] = useState(null);
  const [month, setMonth] = useState(null);
  const [ready, setReady] = useState(false);
  const [joinUrl, setJoinUrl] = useState(null);
  const [toastMsg, setToastMsg] = useState(null);
  const toastTimer = useRef();

  const toast = useCallback((text, error = false) => {
    setToastMsg({ text, error });
    clearTimeout(toastTimer.current);
    toastTimer.current = setTimeout(() => setToastMsg(null), 2600);
  }, []);

  const logout = useCallback(() => { auth.set(null); setUser(null); }, []);

  useEffect(() => {
    auth.onUnauthorized(logout);
    (async () => {
      try {
        const m = await api("/meta");
        setMeta(m);
        setMonth(m.current_month);
        api("/join").then((j) => setJoinUrl(j.url)).catch(() => {});
        if (auth.token) setUser(await api("/me").catch(() => { auth.set(null); return null; }));
      } catch (e) {
        setToastMsg({ text: e.message, error: true });
      } finally {
        setReady(true);
      }
    })();
  }, [logout]);

  const signIn = (data) => { auth.set(data.token); setUser(data.user); };

  return (
    <AppContext.Provider value={{ user, setUser, meta, month, setMonth, ready, toast, signIn, logout, joinUrl }}>
      {children}
      <div className={"toast" + (toastMsg ? " show" : "") + (toastMsg?.error ? " error" : "")} role="status" aria-live="polite">
        {toastMsg?.text}
      </div>
    </AppContext.Provider>
  );
}

/** Load data from the API; re-runs when deps change. */
export function useApi(path, deps = []) {
  const [state, setState] = useState({ data: null, error: null, loading: true });
  const [tick, setTick] = useState(0);
  useEffect(() => {
    let live = true;
    setState((s) => ({ ...s, loading: true }));
    api(path)
      .then((data) => live && setState({ data, error: null, loading: false }))
      .catch((error) => live && setState({ data: null, error, loading: false }));
    return () => { live = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path, tick, ...deps]);
  return { ...state, reload: () => setTick((t) => t + 1) };
}
