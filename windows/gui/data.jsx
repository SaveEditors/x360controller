/* x360 Controller — data + shared components */

// Friendly keyboard key labels — disambiguate D-pad arrows from screen direction text.
function keyLabel(k) {
  const map = {
    'Up':    'Up Arrow',
    'Down':  'Down Arrow',
    'Left':  'Left Arrow',
    'Right': 'Right Arrow',
    ' ':     'Space',
  };
  return map[k] || k;
}

function controlLabel(id) {
  const map = {
    DPAD_UP: 'D-pad Up', DPAD_DOWN: 'D-pad Down', DPAD_LEFT: 'D-pad Left', DPAD_RIGHT: 'D-pad Right',
    L_UP: 'Left Stick Up', L_DOWN: 'Left Stick Down', L_LEFT: 'Left Stick Left', L_RIGHT: 'Left Stick Right',
    R_UP: 'Right Stick Up', R_DOWN: 'Right Stick Down', R_LEFT: 'Right Stick Left', R_RIGHT: 'Right Stick Right',
  };
  return map[id] || id;
}

const BUTTONS = [
  { id: 'A', group: 'face', key: 'A' },
  { id: 'B', group: 'face', key: 'B' },
  { id: 'X', group: 'face', key: 'X' },
  { id: 'Y', group: 'face', key: 'Y' },
  { id: 'Guide', group: 'system', key: 'G', chord: 'LB + RB + Start' },
  { id: 'Start', group: 'system', key: 'Enter' },
  { id: 'Back',  group: 'system', key: 'Backspace' },
  { id: 'LB', group: 'shoulders', key: '2' },
  { id: 'RB', group: 'shoulders', key: '3' },
  { id: 'LS', group: 'clicks', key: '[' },
  { id: 'RS', group: 'clicks', key: ']' },
  { id: 'Up',    group: 'dpad', key: 'Up' },
  { id: 'Down',  group: 'dpad', key: 'Down' },
  { id: 'Left',  group: 'dpad', key: 'Left' },
  { id: 'Right', group: 'dpad', key: 'Right' },
];

const TRIGGERS = [
  { id: 'LT', key: '1' },
  { id: 'RT', key: '4' },
];

const STICKS = [
  { id: 'L', name: 'Left Stick',  keys: { up: 'Numpad8', down: 'Numpad5', left: 'Numpad4', right: 'Numpad6' } },
  { id: 'R', name: 'Right Stick', keys: { up: 'I',       down: 'K',       left: 'J',       right: 'L' } },
];

const HOTKEYS = [
  ['Backspace', 'Back'],
  ['Enter', 'Start'],
  ['Left', 'D-pad Left'],
  ['Up', 'D-pad Up'],
  ['Right', 'D-pad Right'],
  ['Down', 'D-pad Down'],
  ['1', 'Left Trigger'],
  ['2', 'Left Bumper'],
  ['3', 'Right Bumper'],
  ['4', 'Right Trigger'],
  ['A', 'A'],
  ['B', 'B'],
  ['G', 'Guide'],
  ['I', 'Right Stick Up'],
  ['J', 'Right Stick Left'],
  ['K', 'Right Stick Down'],
  ['L', 'Right Stick Right'],
  ['X', 'X'],
  ['Y', 'Y'],
  ['Numpad4', 'Left Stick Left'],
  ['Numpad5', 'Left Stick Down'],
  ['Numpad6', 'Left Stick Right'],
  ['Numpad8', 'Left Stick Up'],
  ['[', 'Left Stick Click'],
  [']', 'Right Stick Click'],
];

const CHORDS = [
  { components: ['LB', 'RB', 'START'], target: 'GUIDE', action: 'GUIDE', enabled: true, consume: true },
];

window.X360_DATA = { BUTTONS, TRIGGERS, STICKS, HOTKEYS, CHORDS };

/* ===== Shared components ===== */

function Section({ title, hint, right, children, tight, className, bodyClassName }) {
  return (
    <section className={"section" + (className ? " " + className : "")}>
      <header>
        <h2>{title}</h2>
        {hint ? <span className="hint">{hint}</span> : null}
        <span className="spacer"></span>
        {right}
      </header>
      <div className={"body" + (tight ? " tight" : "") + (bodyClassName ? " " + bodyClassName : "")}>{children}</div>
    </section>
  );
}

function Tile({ name, value, bind, chord, active, pass, untested, tag, fill }) {
  const cls = [
    "tile",
    active ? "active" : "",
    pass ? "pass" : "",
    untested ? "untested" : "",
  ].filter(Boolean).join(" ");
  return (
    <div className={cls}>
      <div className="t-name">{name}</div>
      {tag ? <div className="t-tag">{tag}</div> : null}
      <div className="t-val">{value}</div>
      {(bind || chord) ? (
        <div className="t-bind">
          {bind ? <span>{bind}</span> : null}
          {bind && chord ? <span>  ·  </span> : null}
          {chord ? <span className="chord">{chord}</span> : null}
        </div>
      ) : null}
      {fill !== undefined ? <span className="trig-fill" style={{ "--w": fill + "%" }}></span> : null}
    </div>
  );
}

function Stick({ x, y, label, keys, vx, vy, dir, bindOnly }) {
  // x, y are -1..1
  const nx = (x || 0) * 32;
  const ny = -(y || 0) * 32;
  const rows = [
    ['↑', 'Up',    keys.up],
    ['↓', 'Down',  keys.down],
    ['←', 'Left',  keys.left],
    ['→', 'Right', keys.right],
  ];
  return (
    <div className="stick-row">
      <div className="stick">
        <div className="nub" style={{ "--x": nx + "px", "--y": ny + "px" }}></div>
      </div>
      <dl className="stick-meta">
        <dt>X</dt><dd>{(vx ?? 0) > 0 ? "+" : ""}{vx ?? 0}</dd>
        <dt>Y</dt><dd>{(vy ?? 0) > 0 ? "+" : ""}{vy ?? 0}</dd>
        <dt>Dir</dt><dd>{dir || "Center"}</dd>
        {bindOnly ? null : (
          <div className="bind">
            {rows.map(([arrow, dirName, k]) => (
              <span className="row" key={dirName}>
                <span className="ar">{arrow}</span>
                <span>{dirName}</span>
                <span className="kbd">{keyLabel(k)}</span>
              </span>
            ))}
          </div>
        )}
      </dl>
    </div>
  );
}

function Banner({ kind = "info", children }) {
  return (
    <div className={"banner " + kind}>
      <span className="ic"></span>
      <span>{children}</span>
    </div>
  );
}

function Badge({ kind, children }) {
  return <span className={"badge " + (kind || "muted")}>{children}</span>;
}

function Dialog({ title, onClose, children, footer }) {
  return (
    <div className="dialog-backdrop" onClick={onClose}>
      <div className="dialog" onClick={e => e.stopPropagation()}>
        <div className="d-head">
          <h3>{title}</h3>
          <button className="x" onClick={onClose} aria-label="Close">✕</button>
        </div>
        <div className="d-body">{children}</div>
        {footer ? <div className="d-foot">{footer}</div> : null}
      </div>
    </div>
  );
}

Object.assign(window, { Section, Tile, Stick, Banner, Badge, Dialog, keyLabel, controlLabel });
