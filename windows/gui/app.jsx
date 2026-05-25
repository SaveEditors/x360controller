/* x360 Controller - main app shell */

const { useState, useEffect } = React;
const { HOTKEYS, CHORDS } = window.X360_DATA;

const TABS = [
  { id: 'live',     label: 'Live' },
  { id: 'hotkeys',  label: 'Hotkeys' },
  { id: 'chords',   label: 'Chords' },
  { id: 'test',     label: 'Test' },
  { id: 'settings', label: 'Settings' },
  { id: 'logs',     label: 'Logs' },
];

const EMPTY_STATE = {
  active: {},
  triggers: { LT: 0, RT: 0 },
  sticks: { L: { x: 0, y: 0 }, R: { x: 0, y: 0 } },
  actions: [],
};
const LIVE_STATE_INTERVAL_MS = 33;
const FULL_STATUS_INTERVAL_MS = 2000;
const LIVE_STATUS_FIELDS = ['running', 'error', 'state', 'packet', 'packet_bytes', 'updates', 'controller_index', 'actions', 'chords_active', 'test'];

function mergeStatus(prev, next) {
  if (!prev || (Number(next?.updates || 0) >= Number(prev?.updates || 0))) return next;
  const merged = { ...next };
  LIVE_STATUS_FIELDS.forEach((key) => {
    merged[key] = prev[key];
  });
  return merged;
}

function apiFetch(path, options) {
  return fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...(options || {}),
  }).then(async (res) => {
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || res.statusText);
    return data;
  });
}

function fmtUptime(seconds) {
  const s = Math.max(0, Number(seconds || 0));
  const h = String(Math.floor(s / 3600)).padStart(2, '0');
  const m = String(Math.floor((s % 3600) / 60)).padStart(2, '0');
  const sec = String(Math.floor(s % 60)).padStart(2, '0');
  return `${h}:${m}:${sec}`;
}

function peerText(peer) {
  return Array.isArray(peer) ? `${peer[0]}:${peer[1]}` : 'none';
}

function App() {
  const [tab, setTab] = useState('live');
  const [status, setStatus] = useState(null);
  const [hotkeys, setHotkeys] = useState(HOTKEYS.slice());
  const [chords,  setChords]  = useState(CHORDS.slice());
  const [error, setError] = useState('');
  const [scale, setScale] = useState('compact');
  const [theme, setTheme] = useState('dark');

  const state = status?.state || EMPTY_STATE;
  const settings = status?.settings || {};
  const running = !!status?.running;

  const refresh = () => apiFetch('/api/status')
    .then((data) => {
      setStatus((prev) => mergeStatus(prev, data));
      setHotkeys(data.hotkeys || []);
      setChords(data.chords || []);
      setScale(data.settings?.ui_scale || 'compact');
      setTheme(data.settings?.theme || 'dark');
      setError(data.error || '');
    })
    .catch((exc) => setError(exc.message || String(exc)));

  const refreshLiveState = () => apiFetch('/api/state')
    .then((data) => {
      setStatus((prev) => ({
        ...(prev || {}),
        running: data.running,
        error: data.error,
        state: data.state,
        packet: data.packet,
        packet_bytes: data.packet_bytes,
        updates: data.updates,
        controller_index: data.controller_index,
        actions: data.actions,
        chords_active: data.chords_active,
        test: data.test,
      }));
      setError(data.error || '');
    })
    .catch((exc) => setError(exc.message || String(exc)));

  useEffect(() => {
    refresh();
    let liveBusy = false;
    const liveId = setInterval(() => {
      if (liveBusy) return;
      liveBusy = true;
      refreshLiveState().finally(() => {
        liveBusy = false;
      });
    }, LIVE_STATE_INTERVAL_MS);
    const fullId = setInterval(refresh, FULL_STATUS_INTERVAL_MS);
    return () => {
      clearInterval(liveId);
      clearInterval(fullId);
    };
  }, []);

  useEffect(() => {
    document.documentElement.dataset.scale = scale;
  }, [scale]);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  const post = (path, body) => apiFetch(path, {
    method: 'POST',
    body: body === undefined ? '{}' : JSON.stringify(body),
  }).then((data) => {
    if (data.status) setStatus(data.status);
    else setStatus(data);
    refresh();
    return data;
  }).catch((exc) => setError(exc.message || String(exc)));

  const updateSettings = (patch) => post('/api/settings', patch);
  const updateHotkeys = (items) => post('/api/hotkeys', { hotkeys: items });
  const updateChords = (items) => post('/api/chords', { chords: items });
  const resetTest = () => post('/api/test/reset', {});

  const headerStatus = running
    ? <span className="conn-pill"><span className="dot"></span>{status?.console_clients ? 'Console connected' : 'Server running'}</span>
    : <span className="conn-pill off"><span className="dot"></span>Stopped</span>;

  return (
    <div className="win">
      <header className="app-header">
        <div className="brand">
          <div className="brand-title">
            <h1><span>x360</span> Controller</h1>
          </div>
        </div>
        <div className="header-status">
          {headerStatus}
          <div className="meta-row">
            <span>Bind <b style={{color:'var(--txt-2)'}}>{status?.host || '0.0.0.0'}:{status?.port || 3000}</b></span>
            <span>PC <b style={{color:'var(--txt-2)'}}>{status?.pc_ip || '127.0.0.1'}</b></span>
            <span>Console <b style={{color:'var(--txt-2)'}}>{peerText(status?.console_peer)}</b></span>
            <span>Clients <b style={{color:'var(--txt-2)'}}>{status?.clients ?? 0}</b></span>
            <span>Uptime <b style={{color:'var(--txt-2)'}}>{fmtUptime(status?.uptime)}</b></span>
          </div>
        </div>
      </header>

      {error ? <div style={{padding:'8px 14px'}}><Banner kind="err">{error}</Banner></div> : null}

      <nav className="tabbar" role="tablist">
        {TABS.map(t => (
          <button key={t.id} className={"tab " + (tab === t.id ? "active" : "")} onClick={() => setTab(t.id)}>
            {t.label}
            {t.id === 'hotkeys' ? <span className="count">{hotkeys.length}</span> : null}
            {t.id === 'chords'  ? <span className="count">{chords.length}</span> : null}
          </button>
        ))}
      </nav>

      <main className="pane" data-screen-label={tab}>
        {tab === 'live'     && <LiveTab state={state} status={status} settings={settings} start={() => post('/api/start')} stop={() => post('/api/stop')} updateSettings={updateSettings} />}
        {tab === 'hotkeys'  && <HotkeysTab hotkeys={hotkeys} updateHotkeys={updateHotkeys} />}
        {tab === 'chords'   && <ChordsTab chords={chords} updateChords={updateChords} />}
        {tab === 'test'     && <TestTab status={status} resetTest={resetTest} />}
        {tab === 'settings' && <SettingsTab settings={settings} running={running} updateSettings={updateSettings} scale={scale} setScale={(v) => { setScale(v); updateSettings({ui_scale: v}); }} theme={theme} setTheme={(v) => { setTheme(v); updateSettings({theme: v}); }} />}
        {tab === 'logs'     && <LogsTab logs={status?.logs || []} settings={settings} refresh={refresh} />}
      </main>

      <footer className="footer">
        <span className={"msg " + (running ? "is-running" : "is-stopped")}>{running ? "Server running" : "Server stopped"}</span>
        <span className="footer-source">Github.com/SaveEditors</span>
        <span className="chip"><span className="dot"></span>{status?.host || '0.0.0.0'}:{status?.port || 3000}</span>
        <span className="chip"><span className="dot"></span>PC {status?.pc_ip || '127.0.0.1'}</span>
        <span className="chip"><span className="dot"></span>Console {peerText(status?.console_peer)}</span>
        <span className="chip">Clients <b>{status?.clients ?? 0}</b></span>
        <span className="chip">Updates <b>{status?.updates ?? 0}</b></span>
      </footer>
    </div>
  );
}

ReactDOM.createRoot(document.getElementById('root')).render(<App />);
