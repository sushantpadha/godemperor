const $ = (s) => document.querySelector(s);
const esc = (s) =>
  String(s ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
let lines,
  state,
  revision,
  line,
  take,
  tools,
  range,
  expanded = false,
  pending = false,
  saving = false,
  conflict = false,
  pair;
const key = () => take.id;
const review = () => (state.reviews[key()] ??= { grades: {}, annotations: [] });
const button = (label, action, cls = "") => {
  const b = document.createElement("button");
  b.textContent = label;
  b.onclick = action;
  b.className = cls;
  return b;
};
const post = (path, obj) =>
  fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(obj),
  });
async function save() {
  pending = true;
  if (saving || conflict) return;
  saving = true;
  try {
    while (pending) {
      pending = false;
      $("#saveStatus").textContent = "Saving…";
      const response = await post("/api", { state, revision });
      if (!response.ok) {
        conflict = response.status === 409;
        throw Error();
      }
      revision = (await response.json()).revision;
    }
    $("#saveStatus").textContent = "Saved";
  } catch {
    pending = true;
    $("#saveStatus").textContent = conflict
      ? "Conflict — reload before editing"
      : "Save failed — edit to retry";
  } finally {
    saving = false;
  }
}
window.onbeforeunload = (e) => {
  if (saving || pending) e.preventDefault();
};
function library() {
  const list = $("#lineList");
  list.replaceChildren();
  state.order.forEach((id, i) => {
    const l = lines.find((l) => l.id === id);
    if (!l) return;
    const row = button(
      "",
      () => select(l),
      "line-item " + (line === l ? "selected" : ""),
    );
    row.innerHTML =
      "<b>" +
      (i + 1) +
      "</b> " +
      esc(l.text) +
      " <small> · " +
      (l.id.startsWith("movie/") ? "film · " : "god-emperor · ") +
      l.takes.length +
      "</small>";
    row.draggable = true;
    row.ondragstart = (e) => e.dataTransfer.setData("text/plain", id);
    row.ondragover = (e) => e.preventDefault();
    row.ondrop = (e) => {
      e.preventDefault();
      const a = state.order.indexOf(e.dataTransfer.getData("text/plain"));
      if (a < 0) return;
      state.order.splice(i, 0, ...state.order.splice(a, 1));
      library();
      save();
    };
    const tr = document.createElement("tr");
    const td = tr.insertCell();
    td.append(row);
    const play = tr.insertCell();
    for (const t of l.takes.filter(
      (t) => t.original || t === l.takes.find((x) => !x.original),
    )) {
      const b = button(t.original ? "▶ Film" : "▶ Latest", () => {
        select(l, t);
        $("#audio").play();
      });
      b.title = t.label;
      play.append(b);
    }
    list.append(tr);
  });
  $("#lineIndex").textContent = state.order.indexOf(line.id) + 1;
  $("#queueCount").textContent = state.queue.length;
}
function select(l, t = l.takes[0]) {
  line = l;
  expanded = false;
  pair = null;
  $("#empty").hidden = true;
  $("#detail").hidden = false;
  $("#lineId").textContent = l.id;
  $("#lineText").value = l.text;

  library();
  choose(t);
}
function choose(t) {
  take = t;
  range = null;
  tools?.dispose();
  const old = $("#audio");
  old.pause();
  const a = old.cloneNode(false);
  old.replaceWith(a);
  $("#annotationHint").textContent = "Drag on the waveform to select a range";
  tools = window.toolsFor(a, pair ? { url: t.url, match: true } : t, (s, e) => {
    range = [s, e];
    $("#annotationHint").textContent =
      s.toFixed(2) + " – " + e.toFixed(2) + " s";
  });
  $("#takeLabel").textContent = pair
    ? "Take " + (pair.indexOf(t) ? "B" : "A")
    : t.label;
  $("#takeMeta").textContent = t.original
    ? "Reference recording"
    : t.note || "Recording";
  $("#favorite").hidden = !!pair;
  $("#favorite").textContent = "☆";
  recordings();
  render();
}
function recordings() {
  const view = $("#takes");
  view.replaceChildren();
  const items =
    pair ||
    line.takes.filter(
      (t, i) =>
        expanded ||
        t.original ||
        i < 4 ||
        t === take ||
        t.label === "v4.1" ||
        t.label.includes("actor / "),
    );
  if (!pair)
    items.sort(
      (a, b) =>
        Number(b.original) - Number(a.original) ||
        a.label.slice(-3).localeCompare(b.label.slice(-3)),
    );
  items.forEach((t, i) =>
    view.append(
      button(
        pair ? "AB"[i] : t.label,
        () => {
          choose(t);
          $("#audio").play();
        },
        "take " + (t === take ? "selected" : ""),
      ),
    ),
  );
  $("#showHistory").hidden = !!pair;
  $("#showHistory").textContent = expanded
    ? "Recent only"
    : "All recordings (" + line.takes.length + ")";
  $("#pairControls").replaceChildren();
  if (pair)
    for (const vote of ["A", "B", "Either", "Neither"])
      $("#pairControls").append(
        button(vote, () => {
          (state.comparisons ??= []).push({
            ids: pair.map((t) => t.id),
            reversed: pair.reversed,
            vote,
          });
          pair = null;
          save();
          choose(take);
        }),
      );
}
$("#pair").onclick = () => {
  if (pair) {
    pair = null;
    choose(take);
    return;
  }
  const other = line.takes
    .filter((t) => t !== take)
    .sort(
      (a, b) =>
        Number(b.label.slice(-3) === take.label.slice(-3)) -
        Number(a.label.slice(-3) === take.label.slice(-3)),
    );
  if (!other.length) return;
  const n = prompt(
    "Compare against which recording?\n" +
      other.map((t, i) => i + 1 + "  " + t.label).join("\n"),
  );
  if (!other[n - 1]) return;
  pair = [take, other[n - 1]];
  const prior = state.comparisons || [];
  const reverse =
    prior.length % 2 === 0 ? Math.random() < 0.5 : !prior.at(-1).reversed;
  if (reverse) pair.reverse();
  pair.reversed = reverse;
  choose(pair[0]);
};
function relevant() {
  return state.requirements.filter(
    (q) =>
      !q.retired &&
      (!q.line || q.line === line.id) &&
      (q.group !== "Film Line Reproduction" || take.film),
  );
}
function render() {
  for (const s of [".review-grid", ".player-tools"])
    $(s).style.display = pair ? "none" : "";
  if (pair) return;
  const r = review();
  for (const [k, id] of [
    ["likeness", "likeValue"],
    ["satisfaction", "satValue"],
  ]) {
    $("#" + k).value = r[k] || 3;
    $("#" + id).textContent = r[k] || "—";
  }
  $("#notes").value = r.comment || "";
  $("#rejected").checked = !!r.rejected;
  $("#annotations").replaceChildren(
    ...r.annotations.map((a) =>
      button(a.start.toFixed(2) + "s · " + a.text, () => {
        $("#audio").currentTime = a.start;
        $("#audio").play();
      }),
    ),
  );
  const container = $("#requirements");
  container.replaceChildren();
  const req = relevant();
  for (const group of ["Basics", "Character", "Film Line Reproduction"]) {
    const entries = req.filter((q) => q.group === group);
    if (group === "Film Line Reproduction" && !take.film) continue;
    const h = document.createElement("h4");
    h.textContent = group + " ";
    h.append(
      button("Pass group", () => {
        for (const q of entries) if (q.approved) r.grades[q.id] = "pass";
        save();
        render();
      }),
    );
    if (group !== "Basics")
      h.append(button("+ Add", () => addRequirement(group)));
    container.append(h);
    for (const q of entries) {
      const row = document.createElement("div");
      row.className = "req req-body";
      row.innerHTML = "<span>" + esc(q.text) + "</span>";
      if (q.approved)
        for (const grade of ["pass", "fail"])
          row.append(
            button(
              grade,
              () => {
                r.approved = false;
                r.grades[q.id] = r.grades[q.id] === grade ? null : grade;
                save();
                render();
              },
              r.grades[q.id] === grade ? grade : "",
            ),
          );
      else
        row.append(
          button("Approve rule", () => {
            q.approved = true;
            save();
            render();
          }),
        );
      row.append(
        button("Edit", () => {
          const text = prompt(
            "Edit this rule. Put each new rule on its own line. Clear to retire.",
            q.text,
          );
          if (text === null || text === q.text) return;
          q.retired = true;
          for (const part of text.split("\n").filter((x) => x.trim()))
            state.requirements.push({
              ...q,
              id: crypto.randomUUID(),
              text: part,
              approved: false,
              retired: false,
            });
          save();
          render();
        }),
      );
      container.append(row);
    }
  }
  const active = req.filter((q) => q.approved);
  const changed =
    r.approved &&
    JSON.stringify(r.approvedRules) !== JSON.stringify(active.map((q) => q.id));
  const ok =
    active.length &&
    active.every((q) => r.grades[q.id] === "pass") &&
    r.likeness === 5 &&
    r.satisfaction === 5 &&
    !r.rejected;
  const status = $("#approval");
  status.textContent = r.rejected
    ? "Rejected"
    : r.approved && ok && !changed
      ? "Approved"
      : r.approved
        ? "Reassess"
        : "Incomplete";
  if (ok && (!r.approved || changed))
    status.replaceChildren(
      button("Approve take", () => {
        r.approved = true;
        r.approvedRules = active.map((q) => q.id);
        save();
        render();
      }),
    );
  $("#past").replaceChildren(
    button("Review history", async () => {
      const rows = await (await fetch("/history")).json();
      const last = rows.slice(0, 10);
      const id = prompt(
        "Open saved JSON revision\n" +
          last.map(([n, date]) => n + " · " + date + " UTC").join("\n"),
      );
      if (id && /^\d+$/.test(id))
        window.open("/history/" + id, "_blank", "noopener");
    }),
  );
}
function addRequirement(group) {
  const text = prompt("New requirement");
  if (!text) return;
  state.requirements.push({
    id: crypto.randomUUID(),
    group,
    text,
    line: group === "Character" ? "" : line.id,
    approved: true,
  });
  save();
  render();
}
$("#notes").oninput = (e) => {
  review().comment = e.target.value;
  save();
};
for (const k of ["likeness", "satisfaction", "rejected"])
  $("#" + k).oninput = (e) => {
    review()[k] = k === "rejected" ? e.target.checked : +e.target.value;
    review().approved = false;
    save();
    render();
  };
$("#play").onclick = () =>
  $("#audio").paused ? $("#audio").play() : $("#audio").pause();
$("#showHistory").onclick = () => {
  expanded = !expanded;
  recordings();
};
$("#annotate").onclick = () => {
  const text = prompt("What did you hear?");
  if (!text) return;
  const [start, end] = range || [
    $("#audio").currentTime,
    $("#audio").currentTime,
  ];
  const req = relevant(),
    i = prompt(
      "Optional rule number\n" +
        req.map((q, i) => i + 1 + " " + q.text).join("\n"),
    );
  review().annotations.push({
    start,
    end,
    text,
    requirement: req[i - 1]?.id || "",
  });
  save();
  render();
};
$("#favorite").onclick = async () => {
  const id = take.id;
  const r = await post("/favorite", { id });
  if (take.id === id) $("#favorite").textContent = r.ok ? "★" : "Failed";
};
$("#queueBtn").onclick = () => {
  if (!pair && !state.queue.includes(take.id)) {
    state.queue.push(take.id);
    library();
    save();
  }
};
$("#next").onclick = () => {
  if (!state.queue.length) return;
  const id = state.queue[state.cursor++ % state.queue.length];
  const l = lines.find((l) => l.takes.some((t) => t.id === id));
  if (l)
    select(
      l,
      l.takes.find((t) => t.id === id),
    );
  save();
};
fetch("/api")
  .then((r) => r.json())
  .then((data) => {
    ({ lines, state, revision } = data);
    $("#saveStatus").textContent = "Saved";
    const l = state.order
      .map((id) => lines.find((l) => l.id === id))
      .find(Boolean);
    if (l) select(l);
    else $("#empty").textContent = "Add a WAV to examples/demo/ and reload to begin listening.";
  })
  .catch((e) => {
    $("#saveStatus").textContent = "Unable to load library";
    $("#empty").textContent = "Reload to try again.";
    console.error(e);
  });
