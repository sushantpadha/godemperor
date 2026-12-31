const $ = (s) => document.querySelector(s);
const ABOUT = {
  "ge-17-ref-040802": "control B: 04+08+02",
  "ge-17-ref-04080205": "B, then 05 (Doom last)",
  "ge-17-ref-05040802": "05 (Doom first), then B",
  "ge-17-ref-040805": "04+08+05 (05 replaces 02)",
  "ge-17-ref-040801": "04+08+01 (01 replaces 02)",
  "ge-17-ref-040802t": "B, more random sampling",
};
const CHAINS = {
  mixB: "effect B + EQ + grit",
  bass: "EQ + grit only",
  "": "Dry, no effects",
};
const ROWS = ["a-controller", "c-meeting", "ls-one-thing", "m-pizza"];
const CLIPS = ["04", "05", "06", "09", "02", "08"];
let chain = "mixB";
let data, state, revision, cells, cursor, playing, auto = false;
let ctx, source;
const buffers = {};
const stored = (k, fallback) => {
  try { return JSON.parse(localStorage.getItem(k)) || fallback; } catch { return fallback; }
};
const chosen = { runs: new Set(stored("mx5-runs", RUNS)), rows: new Set(stored("mx5-rows", ROWS)) };

let saving = Promise.resolve();
function save(change) {
  change(state);
  saving = saving.then(async () => {
    $("#status").textContent = "Saving…";
    const post = () => fetch("/api", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ state, revision }) });
    let r = await post();
    if (r.status === 409) {
      // The other tab saved first. Take its state and apply this change again.
      ({ state, revision } = await (await fetch("/api")).json());
      change(state);
      r = await post();
    }
    if (!r.ok) throw Error();
    revision = (await r.json()).revision;
    $("#status").textContent = "Saved";
  }).catch(() => ($("#status").textContent = "Save failed"));
}

// Play every take at the same loudness.
async function play(id) {
  ctx ??= new AudioContext();
  playing = id;
  buffers[id] ??= await ctx.decodeAudioData(await (await fetch("/audio/" + id)).arrayBuffer());
  if (playing !== id) return;
  if (source) { source.onended = null; source.stop(); }
  const samples = buffers[id].getChannelData(0);
  let sum = 0, n = 0, peak = 0;
  for (const x of samples) {
    peak = Math.max(peak, Math.abs(x));
    if (Math.abs(x) > 0.015) { sum += x * x; n++; }
  }
  const gain = ctx.createGain();
  gain.gain.value = Math.min(0.1 / Math.sqrt(sum / (n || 1) || 1), 0.98 / (peak || 1));
  source = ctx.createBufferSource();
  source.buffer = buffers[id];
  source.connect(gain).connect(ctx.destination);
  source.onended = () => auto && setTimeout(() => move(1), 350);
  source.start();
}
function focus(i, andPlay = true) {
  if (i < 0 || i >= cells.length) { auto = false; return; }
  document.querySelector(".t.cur")?.classList.remove("cur");
  cursor = i;
  const b = cells[i];
  b.classList.add("cur", "heard");
  b.scrollIntoView({ block: "nearest", inline: "nearest" });
  if (andPlay) play(b.dataset.id);
}
const move = (d) => focus((cursor ?? -1) + d);
function mark(value) {
  if (cursor == null) return;
  const b = cells[cursor], id = b.dataset.id;
  b.classList.remove("best", "ok", "bad");
  if (value) b.classList.add(value);
  save((s) => {
    s.matrix ??= {};
    if (value) s.matrix[id] = value; else delete s.matrix[id];
  });
}
document.onkeydown = (e) => {
  if (e.target.matches("textarea, input") || e.ctrlKey || e.metaKey) return;
  const k = e.key.toLowerCase();
  if (k === "arrowright") { auto = false; move(1); }
  else if (k === "arrowleft") { auto = false; move(-1); }
  else if (k === " ") { auto = false; focus(cursor ?? 0); }
  else if (k === "a") { auto = !auto; if (auto) focus(cursor ?? 0); }
  else if (k === "[" || k === "]") {
    const keys = Object.keys(CHAINS), at = cursor;
    const next = keys[(keys.indexOf(chain) + (k === "]" ? 1 : keys.length - 1)) % keys.length];
    $("#chain").value = next;
    chain = next;
    draw();
    if (at != null) focus(at);
  }
  else if ("0123".includes(k)) mark([null, "bad", "ok", "best"][+k]);
  else return;
  e.preventDefault();
};

function picker(el, kind, items, label) {
  for (const item of items) {
    const l = document.createElement("label"), box = document.createElement("input");
    box.type = "checkbox";
    box.checked = chosen[kind].has(item);
    box.onchange = () => {
      box.checked ? chosen[kind].add(item) : chosen[kind].delete(item);
      try { localStorage.setItem("mx5-" + kind, JSON.stringify([...chosen[kind]])); } catch {}
      draw();
    };
    l.append(box, " " + label(item));
    el.append(l);
  }
}
function draw() {
  const table = $("#matrix");
  table.replaceChildren();
  const rank = (r) => (RUNS.includes(r) ? RUNS.indexOf(r) : RUNS.length);
  const runs = data.runs.filter((r) => !r.includes("@") && chosen.runs.has(r)).sort((a, b) => rank(a) - rank(b));
  const head = table.createTHead().insertRow();
  head.append(document.createElement("th"));
  for (const run of runs) {
    const th = document.createElement("th");
    th.textContent = ABOUT[run] || run;
    const id = document.createElement("small");
    id.textContent = chain && data.runs.includes(run + "@" + chain) ? run + " · " + CHAINS[chain] : run + " · dry";
    const note = document.createElement("textarea");
    note.rows = 2;
    note.placeholder = "Note on this experiment";
    note.value = state.matrixNotes?.[run] || "";
    note.onchange = () => save((s) => ((s.matrixNotes ??= {})[run] = note.value));
    th.append(id, note);
    head.append(th);
  }
  const body = table.createTBody();
  cells = [];
  cursor = null;
  for (const slug of data.slugs.filter((s) => chosen.rows.has(s))) {
    const tr = body.insertRow(), th = document.createElement("th");
    th.textContent = data.text[slug];
    tr.append(th);
    for (const run of runs) {
      const div = document.createElement("div");
      div.className = "cell";
      const dry = data.takes[slug][run] || [], wet = data.takes[slug][run + "@" + chain] || [];
      dry.forEach((source, i) => {
        const t = (chain && wet.find((w) => w.name === source.name)) || source;
        const b = document.createElement("button"), at = cells.length;
        b.className = "t " + (state.matrix?.[t.id] || "") + (source.note ? " generic" : "");
        b.textContent = i + 1;
        b.title = t.name + (source.note ? " · " + source.note : "");
        b.dataset.id = t.id;
        b.onclick = () => { auto = false; focus(at); };
        cells.push(b);
        div.append(b);
      });
      tr.insertCell().append(div);
    }
  }
}
fetch("/api").then((r) => r.json()).then((api) => {
  ({ state, revision } = api);
  data = { text: {}, takes: {}, runs: [], slugs: [] };
  const seen = new Set(), all = new Set();
  for (const line of api.lines)
    for (const t of line.takes) {
      const [run, name] = t.label.split(" / ");
      if (!name || !run.startsWith("ge-")) continue;
      if (!run.includes("@") && !/^ge-fx-/.test(run)) seen.add(run);
      else all.add(run);
      data.text[line.id] = line.text;
      ((data.takes[line.id] ??= {})[run] ??= []).push({ id: t.id, name, note: t.note });
    }
  for (const by of Object.values(data.takes))
    for (const list of Object.values(by)) list.sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }));
  data.runs = [...Object.keys(ABOUT).filter((r) => seen.has(r)), ...[...seen].filter((r) => !ABOUT[r]).sort()];
  data.runs.push(...[...all].filter((r) => r.includes("@")));
  for (const n of CLIPS) {
    const line = api.lines.find((l) => l.id === "movie/" + n);
    const t = line?.takes.find((t) => t.original);
    if (!t) continue;
    const b = document.createElement("button");
    b.className = "t";
    b.textContent = "▶ " + n + " · " + line.text.slice(0, 34);
    b.onclick = () => { auto = false; play(t.id); };
    $("#film").append(b);
  }
  $("#chain").onchange = (e) => { chain = e.target.value; e.target.blur(); draw(); };
  for (const [value, text] of Object.entries(CHAINS)) $("#chain").add(new Option(text, value, false, value === chain));
  data.slugs = Object.keys(data.takes).sort((a, b) => (ROWS.includes(b) - ROWS.includes(a)) || a.localeCompare(b));
  picker($("#runs"), "runs", data.runs.filter((r) => !r.includes("@")), (r) => ABOUT[r] || r);
  picker($("#rows"), "rows", data.slugs, (s) => data.text[s].slice(0, 40));
  draw();
  $("#status").textContent = "Saved";
});
