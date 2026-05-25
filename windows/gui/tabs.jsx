/* x360 Controller - Tab content components */

const { useState, useEffect } = React;
const { BUTTONS, TRIGGERS, STICKS, HOTKEYS, CHORDS } = window.X360_DATA;

const ACTIONS = [
  ['A','A'], ['B','B'], ['X','X'], ['Y','Y'],
  ['GUIDE','Guide'], ['START','Start'], ['BACK','Back'],
  ['LB','Left Bumper'], ['RB','Right Bumper'], ['LT','Left Trigger'], ['RT','Right Trigger'],
  ['LS','Left Stick Click'], ['RS','Right Stick Click'],
  ['DPAD_UP','D-pad Up'], ['DPAD_DOWN','D-pad Down'], ['DPAD_LEFT','D-pad Left'], ['DPAD_RIGHT','D-pad Right'],
  ['L_UP','Left Stick Up'], ['L_DOWN','Left Stick Down'], ['L_LEFT','Left Stick Left'], ['L_RIGHT','Left Stick Right'],
  ['R_UP','Right Stick Up'], ['R_DOWN','Right Stick Down'], ['R_LEFT','Right Stick Left'], ['R_RIGHT','Right Stick Right'],
];

const ACTION_LABEL = Object.fromEntries(ACTIONS);
const COMPONENTS = ACTIONS.map(([id, label]) => ({ id, label })).filter(x => !x.id.includes('_UP') || x.id.startsWith('DPAD') || x.id.startsWith('L_') || x.id.startsWith('R_'));

function actionForControl(id) {
  const map = { Guide: 'GUIDE', Start: 'START', Back: 'BACK', Up: 'DPAD_UP', Down: 'DPAD_DOWN', Left: 'DPAD_LEFT', Right: 'DPAD_RIGHT' };
  return map[id] || id;
}

function bindFor(action, hotkeys) {
  const hit = (hotkeys || []).find(h => h.action === action || h.label === ACTION_LABEL[action]);
  return hit ? "Key " + keyLabel(hit.key || hit.vk) : "Unbound";
}

function chordFor(action, chords) {
  const hit = (chords || []).find(c => (c.action || c.target) === action);
  return hit ? "Chord " + (hit.components || []).join(" + ") : null;
}

function captureKey(e) {
  if (e.code && e.code.startsWith('Numpad')) return e.code;
  if (e.key === ' ') return 'Space';
  if (e.key === 'ArrowUp') return 'Up';
  if (e.key === 'ArrowDown') return 'Down';
  if (e.key === 'ArrowLeft') return 'Left';
  if (e.key === 'ArrowRight') return 'Right';
  return e.key.length === 1 ? e.key.toUpperCase() : e.key;
}

function fmtUptimeLocal(seconds) {
  const s = Math.max(0, Number(seconds || 0));
  return [
    String(Math.floor(s / 3600)).padStart(2, '0'),
    String(Math.floor((s % 3600) / 60)).padStart(2, '0'),
    String(Math.floor(s % 60)).padStart(2, '0'),
  ].join(':');
}

/* ============ LIVE ============ */
function LiveTab({ state, status, settings, start, stop, updateSettings }) {
  const [form, setForm] = useState({ host: '0.0.0.0', port: 3000, slot: 0, rate: 60 });
  const networkLocked = !!status?.running;

  useEffect(() => {
    setForm({
      host: status?.host || settings.host || '0.0.0.0',
      port: status?.port || settings.port || 3000,
      slot: status?.slot ?? settings.slot ?? 0,
      rate: status?.rate || settings.rate || 60,
    });
  }, [status?.host, status?.port, status?.slot, status?.rate]);

  const face = BUTTONS.filter(b => b.group === 'face');
  const sys  = ['Back','Guide','Start'].map(id => BUTTONS.find(b => b.id === id));
  const shld = BUTTONS.filter(b => b.group === 'shoulders');
  const clk  = BUTTONS.filter(b => b.group === 'clicks');
  const dpad = BUTTONS.filter(b => b.group === 'dpad');
  const active = state.active || {};
  const isOn = (id) => !!active[id];

  const renderBtnTile = (b) => {
    const action = actionForControl(b.id);
    return (
      <Tile
        key={b.id}
        name={b.id}
        value={isOn(b.id) ? "ON" : "off"}
        bind={bindFor(action, status?.hotkeys)}
        chord={chordFor(action, status?.chords)}
        active={isOn(b.id)}
      />
    );
  };

  const renderTrig = (t) => (
    <Tile
      key={t.id}
      name={t.id}
      value={String(state.triggers?.[t.id] || 0)}
      bind={bindFor(t.id, status?.hotkeys)}
      active={(state.triggers?.[t.id] || 0) > 0}
      fill={state.triggers?.[t.id] || 0}
    />
  );

  const setField = (key, value) => setForm({ ...form, [key]: value });
  const applyNetwork = () => networkLocked ? null : updateSettings({
    host: form.host,
    port: Number(form.port),
    slot: Number(form.slot),
    rate: Number(form.rate),
  });

  return (
    <div>
      <div className="live-top">
        <Section
          title="Connection"
          hint={networkLocked ? "Stop server to edit network settings" : "Server stopped"}
          right={
            <div className="btn-group">
              <button className="btn danger" disabled={!status?.running} onClick={stop}>■ Stop</button>
              {status?.running ? (
                <button className="btn info" onClick={() => stop().then(start)}>↻ Reconnect</button>
              ) : (
                <button className="btn primary" disabled={status?.running} onClick={start}>● Start</button>
              )}
            </div>
          }
        >
          <fieldset className={"conn-bar " + (networkLocked ? "is-locked" : "")} disabled={networkLocked}>
            <label className="field bind">
              <span>Bind address</span>
              <input className="input" value={form.host} onChange={e => setField('host', e.target.value)} />
            </label>
            <label className="field">
              <span>Port</span>
              <input className="input" value={form.port} onChange={e => setField('port', e.target.value)} style={{width: 78}} />
            </label>
            <label className="field">
              <span>Slot</span>
              <select className="select" value={form.slot} onChange={e => setField('slot', e.target.value)} style={{width: 64}}>
                <option>0</option><option>1</option><option>2</option><option>3</option>
              </select>
            </label>
            <label className="field">
              <span>Rate (Hz)</span>
              <input className="input" value={form.rate} onChange={e => setField('rate', e.target.value)} style={{width: 64}} />
            </label>
            <button type="button" className="btn" onClick={applyNetwork}>Apply</button>
            <span className="spacer"></span>
            <div style={{display: 'flex', flexDirection: 'column', gap: 3, alignItems: 'flex-end'}}>
              {status?.running ? <Badge kind="ok">Running</Badge> : <Badge>Stopped</Badge>}
              <span style={{fontSize: 10, color: 'var(--txt-3)', fontFamily: 'var(--font-mono)'}}>
                {status?.running ? "Uptime " + fmtUptimeLocal(status.uptime) : "—"}
              </span>
            </div>
          </fieldset>
        </Section>

        <Section title="Live output packet" hint="Xbox 360 wire packet">
          <div className="packet">
            <span className="label">Outgoing bytes</span>
            <div className="bytes">{status?.packet_bytes || "00 80 80 7f 7f 08 00 00 00 00"}</div>
            <div style={{display: 'flex', gap: 14, fontSize: 11, color: 'var(--txt-3)', fontFamily: 'var(--font-mono)'}}>
              <span>updates <b style={{color:'var(--txt-1)'}}>{status?.updates ?? 0}</b></span>
              <span>slot <b style={{color:'var(--txt-1)'}}>{status?.slot ?? 0}</b></span>
              <span>controller <b style={{color:'var(--txt-1)'}}>{status?.controller_index ?? "none"}</b></span>
            </div>
          </div>
        </Section>
      </div>

      <div className="col-2">
        <Section title="Sticks">
          <div className="sub-label">Left stick</div>
          <Stick
            x={state.sticks?.L?.x || 0} y={state.sticks?.L?.y || 0}
            vx={status?.state?.axes?.lx || 0}
            vy={status?.state?.axes?.ly || 0}
            dir={dirOf(state.sticks?.L?.x || 0, state.sticks?.L?.y || 0)}
            keys={STICKS[0].keys}
          />
          <div className="sub-label" style={{marginTop: 14}}>Right stick</div>
          <Stick
            x={state.sticks?.R?.x || 0} y={state.sticks?.R?.y || 0}
            vx={status?.state?.axes?.rx || 0}
            vy={status?.state?.axes?.ry || 0}
            dir={dirOf(state.sticks?.R?.x || 0, state.sticks?.R?.y || 0)}
            keys={STICKS[1].keys}
          />
        </Section>

        <Section title="Face / System">
          <div className="sub-label">Face</div>
          <div className="controls-grid face-4">{face.map(renderBtnTile)}</div>
          <div className="sub-label" style={{marginTop: 10}}>System</div>
          <div className="controls-grid sys-3">{sys.map(renderBtnTile)}</div>
        </Section>
      </div>

      <div className="col-2">
        <Section title="Shoulders / Triggers / Clicks">
          <div className="sub-label">Shoulders</div>
          <div className="controls-grid shoulders">{shld.map(renderBtnTile)}</div>
          <div className="sub-label" style={{marginTop: 10}}>Triggers</div>
          <div className="controls-grid shoulders">{TRIGGERS.map(renderTrig)}</div>
          <div className="sub-label" style={{marginTop: 10}}>Stick clicks</div>
          <div className="controls-grid shoulders">{clk.map(renderBtnTile)}</div>
        </Section>

        <Section title="D-pad">
          <div style={{display: 'flex', gap: 16, alignItems: 'center'}}>
            <div className="dpad-pad">
              <div className="tile empty"></div>
              {dpad.filter(d => d.id === 'Up').map(b => <div key={b.id} className={"tile up " + (isOn(b.id) ? "active" : "")}><div className="t-name">↑ Up</div><div className="t-val">{isOn(b.id) ? "ON" : "off"}</div></div>)}
              <div className="tile empty"></div>
              {dpad.filter(d => d.id === 'Left').map(b => <div key={b.id} className={"tile left " + (isOn(b.id) ? "active" : "")}><div className="t-name">← Left</div><div className="t-val">{isOn(b.id) ? "ON" : "off"}</div></div>)}
              <div className="tile empty"></div>
              {dpad.filter(d => d.id === 'Right').map(b => <div key={b.id} className={"tile right " + (isOn(b.id) ? "active" : "")}><div className="t-name">→ Right</div><div className="t-val">{isOn(b.id) ? "ON" : "off"}</div></div>)}
              <div className="tile empty"></div>
              {dpad.filter(d => d.id === 'Down').map(b => <div key={b.id} className={"tile down " + (isOn(b.id) ? "active" : "")}><div className="t-name">↓ Down</div><div className="t-val">{isOn(b.id) ? "ON" : "off"}</div></div>)}
              <div className="tile empty"></div>
            </div>
            <div style={{flex: 1}}>
              <div className="sub-label">Bindings</div>
              <table className="table dpad-binds" style={{fontSize: 11}}>
                <thead><tr><th>D-pad direction</th><th>Keyboard key</th></tr></thead>
                <tbody>{dpad.map(d => <tr key={d.id}><td style={{width: 120}}>D-pad {d.id}</td><td className="mono"><span className="kbd">{bindFor(actionForControl(d.id), status?.hotkeys).replace('Key ', '')}</span></td></tr>)}</tbody>
              </table>
            </div>
          </div>
        </Section>
      </div>
    </div>
  );
}

function dirOf(x, y) {
  const d = Math.hypot(x, y);
  if (d < 0.15) return "Center";
  const ang = Math.atan2(-y, x) * 180 / Math.PI;
  const n = ((Math.round(ang / 45) + 8) % 8);
  return ["E","NE","N","NW","W","SW","S","SE"][n];
}

/* ============ HOTKEYS ============ */
function HotkeysTab({ hotkeys, updateHotkeys }) {
  const [sel, setSel] = useState(0);
  const [editing, setEditing] = useState(null);
  const [adding, setAdding] = useState(false);
  const rows = hotkeys || [];

  const saveRows = (next) => updateHotkeys(next);
  const openEdit = (i) => rows[i] && setEditing({ idx: i, key: rows[i].key, action: rows[i].action });

  return (
    <div>
      <Banner kind="info">Physical Guide button may open Windows Game Bar. Use the Guide chord instead. Edits save to the active settings file.</Banner>
      <div style={{height: 10}}></div>
      <Section
        title="Keyboard bindings"
        hint={rows.length + " mappings"}
        right={<div className="btn-group"><button className="btn" onClick={() => saveRows(HOTKEYS.map(([key, action]) => ({ key, action })))}>Reset</button></div>}
        tight
      >
        <div className="toolbar">
          <button className="btn sm" onClick={() => setAdding(true)}>+ Add</button>
          <button className="btn sm" onClick={() => openEdit(sel)}>Edit</button>
          <button className="btn sm danger" onClick={() => saveRows(rows.filter((_, i) => i !== sel))}>Remove</button>
          <span className="grow"></span>
          <span className="info">Changes apply immediately</span>
        </div>
        <div style={{maxHeight: 480, overflow: 'auto'}}>
          <table className="table">
            <thead><tr><th style={{width: 160}}>Binding</th><th>Action</th><th style={{width: 60}}></th></tr></thead>
            <tbody>
              {rows.map((h, i) => (
                <tr key={(h.vk || h.key) + '-' + i} className={sel === i ? "selected" : ""} onClick={() => setSel(i)} onDoubleClick={() => openEdit(i)}>
                  <td><span className="kbd">{keyLabel(h.key)}</span></td>
                  <td>{h.label || ACTION_LABEL[h.action] || h.action}</td>
                  <td style={{textAlign: 'right'}}><button className="btn sm ghost" onClick={(e) => { e.stopPropagation(); openEdit(i); }}>Edit</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Section>

      {editing && (
        <EditKeyDialog
          init={editing}
          onCancel={() => setEditing(null)}
          onSave={(key, action) => {
            const next = rows.slice();
            next[editing.idx] = { ...rows[editing.idx], key, action };
            saveRows(next);
            setEditing(null);
          }}
        />
      )}
      {adding && (
        <EditKeyDialog
          init={{ key: '', action: 'A' }}
          isNew
          onCancel={() => setAdding(false)}
          onSave={(key, action) => {
            saveRows([{ key, action }, ...rows]);
            setAdding(false);
          }}
        />
      )}
    </div>
  );
}

function EditKeyDialog({ init, onCancel, onSave, isNew }) {
  const [key, setKey] = useState(init.key || '');
  const [action, setAction] = useState(init.action || 'A');
  const [capturing, setCapturing] = useState(isNew && !init.key);

  useEffect(() => {
    if (!capturing) return;
    const onKey = (e) => {
      e.preventDefault();
      setKey(captureKey(e));
      setCapturing(false);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [capturing]);

  return (
    <Dialog
      title={isNew ? "Add keyboard binding" : "Edit keyboard binding"}
      onClose={onCancel}
      footer={<React.Fragment><button className="btn" onClick={onCancel}>Cancel</button><button className="btn primary" disabled={!key} onClick={() => onSave(key, action)}>Save</button></React.Fragment>}
    >
      <div style={{color: 'var(--txt-2)', fontSize: 12}}>Press <b>Capture</b>, then press the key you want to bind. Choose the console action it emits.</div>
      <div className={"capture-target " + (capturing ? "capturing" : "")}>
        <div style={{fontSize: 10, color: 'var(--txt-3)', textTransform: 'uppercase', letterSpacing: 0.6}}>{capturing ? "Listening…" : "Captured key"}</div>
        <div style={{fontSize: 18, fontWeight: 600}}>{capturing ? "Press any key" : (key ? <span className="kbd" style={{fontSize: 14}}>{key}</span> : "—")}</div>
        <button className="btn sm" onClick={() => setCapturing(true)}>● Capture</button>
      </div>
      <label className="field">
        <span>Action</span>
        <select className="select" value={action} onChange={e => setAction(e.target.value)}>
          {ACTIONS.map(([id, label]) => <option key={id} value={id}>{label}</option>)}
        </select>
      </label>
    </Dialog>
  );
}

/* ============ CHORDS ============ */
function ChordsTab({ chords, updateChords }) {
  const [sel, setSel] = useState(0);
  const [editing, setEditing] = useState(null);
  const rows = chords || [];
  const saveRows = (next) => updateChords(next);

  return (
    <div>
      <Banner>Controller chords run controller button combinations into an action. Default <b>LB + RB + Start → Guide</b> keeps Guide reachable when Windows Game Bar captures the physical button.</Banner>
      <div style={{height: 10}}></div>
      <Section
        title="Controller chords"
        hint={rows.length + " active"}
        right={<div className="btn-group"><button className="btn" onClick={() => saveRows(CHORDS.slice())}>Reset defaults</button></div>}
        tight
      >
        <div className="toolbar">
          <button className="btn sm" onClick={() => setEditing({ idx: -1, components: ['LB', 'RB'], target: 'GUIDE', enabled: true, consume: true })}>+ Add chord</button>
          <button className="btn sm" onClick={() => rows[sel] && setEditing({ ...rows[sel], idx: sel })}>Edit</button>
          <button className="btn sm danger" onClick={() => saveRows(rows.filter((_, i) => i !== sel))}>Remove</button>
          <span className="grow"></span>
          <span className="info">{rows.length} saved</span>
        </div>
        <table className="table">
          <thead><tr><th style={{width: '60%'}}>Assigned binding</th><th>Consumes</th><th style={{width: 80}}>Enabled</th><th style={{width: 60}}></th></tr></thead>
          <tbody>
            {rows.map((c, i) => (
              <tr key={i} className={sel === i ? "selected" : ""} onClick={() => setSel(i)}>
                <td><div className="chip-list">{(c.components || []).map((cm, idx) => <React.Fragment key={idx}><span className="ch">{ACTION_LABEL[cm] || cm}</span>{idx < c.components.length - 1 ? <span className="ch plus">+</span> : null}</React.Fragment>)}<span className="ch arrow">→</span><span className="ch target">{ACTION_LABEL[c.action || c.target] || c.label || c.target}</span></div></td>
                <td style={{color: c.consume ? 'var(--txt-1)' : 'var(--txt-3)', fontSize: 11}}>{c.consume ? "Yes" : "No"}</td>
                <td>{c.enabled !== false ? <Badge kind="ok">Yes</Badge> : <Badge>No</Badge>}</td>
                <td style={{textAlign: 'right'}}><button className="btn sm ghost" onClick={(e) => { e.stopPropagation(); setEditing({ ...c, idx: i }); }}>Edit</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </Section>

      {editing && (
        <ChordEditDialog
          init={editing}
          onCancel={() => setEditing(null)}
          onSave={(c) => {
            const next = rows.slice();
            if (editing.idx < 0) next.push(c);
            else next[editing.idx] = c;
            saveRows(next);
            setEditing(null);
          }}
        />
      )}
    </div>
  );
}

function ChordEditDialog({ init, onCancel, onSave }) {
  const [components, setComponents] = useState(init.components || []);
  const [target, setTarget] = useState(init.action || init.target || 'GUIDE');
  const [consume, setConsume] = useState(init.consume ?? true);
  const addComp = (c) => { if (!components.includes(c)) setComponents([...components, c]); };
  const removeComp = (c) => setComponents(components.filter(x => x !== c));

  return (
    <Dialog
      title={init.idx >= 0 ? "Edit chord" : "Add chord"}
      onClose={onCancel}
      footer={<React.Fragment><button className="btn" onClick={onCancel}>Cancel</button><button className="btn primary" disabled={components.length < 2} onClick={() => onSave({ components, target, action: target, enabled: true, consume })}>Save</button></React.Fragment>}
    >
      <label className="field">
        <span>Chord components ({components.length})</span>
        <div className="chip-list" style={{padding: '6px 8px', background: 'var(--bg-input)', border: '1px solid var(--line-2)', borderRadius: 'var(--radius-2)', minHeight: 30}}>
          {components.length === 0 && <span style={{color: 'var(--txt-3)', fontSize: 11}}>Press buttons below to add components.</span>}
          {components.map((c, i) => <React.Fragment key={i}><span className="ch" onClick={() => removeComp(c)} style={{cursor: 'pointer'}}>{ACTION_LABEL[c] || c} ×</span>{i < components.length - 1 ? <span className="ch plus">+</span> : null}</React.Fragment>)}
        </div>
      </label>
      <label className="field">
        <span>Available components</span>
        <div className="chip-list">
          {COMPONENTS.map(c => <button key={c.id} className="ch" style={{cursor: 'pointer', background: components.includes(c.id) ? 'var(--accent-soft)' : 'var(--bg-card-2)'}} onClick={() => components.includes(c.id) ? removeComp(c.id) : addComp(c.id)}>{c.label}</button>)}
        </div>
      </label>
      <label className="field">
        <span>Output action</span>
        <select className="select" value={target} onChange={e => setTarget(e.target.value)}>{ACTIONS.map(([id, label]) => <option key={id} value={id}>{label}</option>)}</select>
      </label>
      <label className="field inline"><input type="checkbox" checked={consume} onChange={e => setConsume(e.target.checked)} /><span>Consume component buttons when chord fires</span></label>
    </Dialog>
  );
}

/* ============ TEST ============ */
function TestTab({ status, resetTest }) {
  const groups = [
    { name: 'Face', ids: ['A','B','X','Y'] },
    { name: 'System', ids: ['BACK','GUIDE','START'] },
    { name: 'Shoulders / Triggers', ids: ['LB','RB','LT','RT'] },
    { name: 'Stick clicks', ids: ['LS','RS'] },
    { name: 'D-pad', ids: ['DPAD_UP','DPAD_DOWN','DPAD_LEFT','DPAD_RIGHT'] },
    { name: 'Left stick', ids: ['L_UP','L_DOWN','L_LEFT','L_RIGHT'] },
    { name: 'Right stick', ids: ['R_UP','R_DOWN','R_LEFT','R_RIGHT'] },
  ];
  const all = groups.flatMap(g => g.ids);
  const tested = new Set(status?.test?.tested || []);
  const active = status?.state?.active || {};
  const passed = all.filter(id => tested.has(id)).length;
  const total = all.length;

  return (
    <div>
      <div className="toolbar-row">
        <span className="label">Press each control. Active controls are live; passed controls were observed by the runtime.</span>
        <span className="grow"></span>
        <span className="count">{passed} / {total}</span>
        <div className="progress-shell"><div style={{width: (passed/total*100) + '%'}}></div></div>
        <button className="btn sm" onClick={resetTest}>Reset</button>
      </div>

      <div className="col-2">
        {groups.map(g => (
          <Section key={g.name} title={g.name}>
            <div className="controls-grid" style={{gridTemplateColumns: g.ids.length > 3 ? 'repeat(2, 1fr)' : 'repeat(' + Math.min(3, g.ids.length) + ', 1fr)'}}>
              {g.ids.map(id => {
                const uiId = { GUIDE:'Guide', START:'Start', BACK:'Back', DPAD_UP:'Up', DPAD_DOWN:'Down', DPAD_LEFT:'Left', DPAD_RIGHT:'Right' }[id] || id;
                const isActive = !!active[id] || !!active[uiId];
                const isPassed = tested.has(id);
                return (
                  <Tile
                    key={id}
                    name={ACTION_LABEL[id] || controlLabel(id)}
                    value={isActive ? "Active" : (isPassed ? "Pass" : "Untested")}
                    bind={bindFor(id, status?.hotkeys)}
                    active={isActive}
                    pass={isPassed}
                    untested={!isPassed && !isActive}
                  />
                );
              })}
            </div>
          </Section>
        ))}
      </div>
    </div>
  );
}

/* ============ SETTINGS ============ */
function SettingsTab({ settings, running, updateSettings, scale, setScale, theme, setTheme }) {
  const [form, setForm] = useState(settings || {});
  useEffect(() => setForm(settings || {}), [settings.host, settings.port, settings.slot, settings.rate]);
  const setField = (key, value) => setForm({ ...form, [key]: value });
  const save = () => {
    const patch = { auto_start: !!form.auto_start };
    if (!running) {
      patch.host = form.host;
      patch.port = Number(form.port);
      patch.slot = Number(form.slot);
      patch.rate = Number(form.rate);
    }
    return updateSettings(patch);
  };

  return (
    <div>
      <Banner kind="info">Runtime changes apply immediately. Hotkeys and chords are edited in their own tabs.</Banner>
      <div style={{height: 10}}></div>

      <div className="col-2">
        <Section title="Network" right={<div className="btn-group"><button className="btn primary" onClick={save}>Save</button></div>}>
          <fieldset className={"kv conn-settings " + (running ? "is-locked" : "")} disabled={running}>
            <div className="k">Bind address</div>
            <div className="v"><input className="input" value={form.host || ''} onChange={e => setField('host', e.target.value)} style={{width: '100%'}} /></div>
            <div className="k">Port</div>
            <div className="v"><input className="input" value={form.port || 3000} onChange={e => setField('port', e.target.value)} style={{width: 120}} /> <span style={{color:'var(--txt-3)', fontSize: 11, marginLeft: 8}}>1 - 65535</span></div>
            <div className="k">Slot</div>
            <div className="v"><select className="select" value={form.slot ?? 0} onChange={e => setField('slot', e.target.value)} style={{width: 100}}><option>0</option><option>1</option><option>2</option><option>3</option></select></div>
            <div className="k">Update rate</div>
            <div className="v"><input className="input" value={form.rate || 60} onChange={e => setField('rate', e.target.value)} style={{width: 80}} /> <span style={{color:'var(--txt-3)', fontSize: 11, marginLeft: 8}}>Hz</span></div>
          </fieldset>
          <div style={{marginTop: 10, fontSize: 11, color: 'var(--txt-3)'}}>{running ? "Stop server to edit network settings." : "0.0.0.0 listens on all interfaces."}</div>
        </Section>

        <Section title="Display">
          <div className="kv">
            <div className="k">UI scale</div>
            <div className="v" style={{display: 'flex', gap: 6}}>
              {[['compact','Compact (90%)'], ['standard','Standard (100%)'], ['large','Large (110%)']].map(([k, label]) => <button key={k} className={"btn " + (scale === k ? "primary" : "")} onClick={() => setScale(k)}>{label}</button>)}
            </div>
            <div className="k">Theme</div>
            <div className="v" style={{display: 'flex', gap: 6}}>
              <button className={"btn " + (theme === 'dark' ? "primary" : "")} onClick={() => setTheme('dark')}>● Dark</button>
              <button className={"btn " + (theme === 'light' ? "primary" : "")} onClick={() => setTheme('light')}>○ Light</button>
            </div>
            <div className="k">Density</div>
            <div className="v" style={{color: 'var(--txt-2)', fontSize: 12}}>Inherits from UI scale. Currently: <b style={{color:'var(--txt-1)'}}>{scale}</b></div>
          </div>
        </Section>
      </div>

      <Section title="Behavior">
        <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8, fontSize: 12, color: 'var(--txt-2)'}}>
          <label className="field inline"><input type="checkbox" checked={!!form.auto_start} onChange={e => setField('auto_start', e.target.checked)} /> <span>Start server automatically on launch</span></label>
          <label className="field inline"><input type="checkbox" checked readOnly /> <span>Keep management API on 127.0.0.1 only</span></label>
        </div>
      </Section>

      <Section title="Settings location">
        <div style={{display: 'flex', flexDirection: 'column', gap: 6}}>
          <div><div className="sub-label">Settings file</div><div className="path-line"><span>{settings.settings_file || 'controlleremu_settings.json'}</span></div></div>
        </div>
      </Section>
    </div>
  );
}

/* ============ LOGS ============ */
const LOG_FULL_TS_RE = /^(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}:\d{2})\s+(.*)$/;
const LOG_TIME_RE = /^(\d{2}:\d{2}:\d{2})\s+(.*)$/;
const LOG_SCOPE_RE = /^\[([^\]]+)\]\s*(.*)$/;
const LOG_LEVELS = { OK: 'ok', SUCCESS: 'ok', INFO: 'info', WARN: 'warn', WARNING: 'warn', ERR: 'err', ERROR: 'err' };

function displayLogScope(scope) {
  return String(scope || '').trim().toUpperCase() === 'WS' ? 'CONSOLE' : scope;
}

function normalizeLogEntry(entry) {
  if (!entry) return { time: '', level: 'info', scope: '', message: '' };
  let time = entry.time || '';
  let level = entry.level || 'info';
  let scope = entry.scope || '';
  let message = String(entry.message || '');

  if (!time && message) {
    let match = message.match(LOG_FULL_TS_RE);
    if (match) {
      time = match[2];
      message = match[3].trim();
    } else {
      match = message.match(LOG_TIME_RE);
      if (match) {
        time = match[1];
        message = match[2].trim();
      }
    }
  }

  const scopeMatch = message.match(LOG_SCOPE_RE);
  if (scopeMatch) {
    scope = scopeMatch[1].trim();
    message = scopeMatch[2].trim();
    level = LOG_LEVELS[scope.toUpperCase()] || level || 'info';
    if (LOG_LEVELS[scope.toUpperCase()]) scope = '';
    else scope = displayLogScope(scope);
  } else {
    const parts = message.split(/\s+/, 2);
    const parsedLevel = parts.length ? LOG_LEVELS[parts[0].toUpperCase()] : null;
    if (parsedLevel) {
      level = parsedLevel;
      message = message.slice(parts[0].length).trim();
    }
  }

  scope = displayLogScope(scope);
  return { ...entry, time, level, scope, message };
}

function logScopeLabel(entry) {
  return `${String(entry.scope || entry.level || 'info').toUpperCase().padEnd(7)} |`;
}

function LogsTab({ logs, settings, refresh }) {
  const [filter, setFilter] = useState('all');
  const lines = (logs || []).map(normalizeLogEntry).filter(l => filter === 'all' || l.level === filter);
  return (
    <div className="logs-tab">
      <Section
        className="logs-events-section"
        bodyClassName="logs-events-body"
        title="Recent events"
        hint="In-app view mirrors runtime events while file logging continues."
        right={<div className="btn-group"><button className="btn sm" onClick={refresh}>Refresh</button></div>}
      >
        <div className="toolbar" style={{marginLeft: -12, marginRight: -12, marginTop: -10, marginBottom: 8, borderRadius: 0, borderTop: 0}}>
          {[['all','All'],['ok','Success'],['info','Info'],['warn','Warn'],['err','Error']].map(([k, lbl]) => <button key={k} className={"btn sm " + (filter === k ? "primary" : "")} onClick={() => setFilter(k)}>{lbl}</button>)}
          <span className="grow"></span>
          <span className="info">{lines.length} entries</span>
        </div>
        <div className="log">
          {lines.map((l, i) => <div key={i}><span className="ts">{l.time || "--:--:--"}</span>{"  "}<span className={"lv-" + (l.level || 'info')}>{logScopeLabel(l)}</span>{"  "}<span>{l.message}</span></div>)}
        </div>
      </Section>

      <Section className="logs-location-section" title="Log location" tight>
        <div style={{display: 'flex', flexDirection: 'column', gap: 6}}>
          <div><div className="sub-label">Log file</div><div className="path-line"><span>{settings?.log_file || 'controlleremu_pc.log'}</span></div></div>
        </div>
      </Section>
    </div>
  );
}

Object.assign(window, { LiveTab, HotkeysTab, ChordsTab, TestTab, SettingsTab, LogsTab });
