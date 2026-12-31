"""Draw the report figures from run records. Run from the repo root; reads only."""
import collections, json, sqlite3, sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.dont_write_bytecode = True
sys.path[:0] = ["experiments/ge", "."]
from screen import faults
import room

OUT = Path("private/reports/current/figures"); RUNS = Path("private/runs")
OUT.mkdir(parents=True, exist_ok=True)
BLUE, ORANGE, GREEN, PURPLE, RED = "#2a78d6", "#e0703a", "#2e9e6a", "#7a5cc7", "#c8443a"
plt.rcParams.update({"font.family": "sans-serif", "font.size": 10, "svg.fonttype": "path",
                     "axes.spines.top": False, "axes.spines.right": False})
room.catalog()
state = json.loads(sqlite3.connect("file:private/room.sqlite?mode=ro", uri=True)
                   .execute("select body from revisions order by id desc limit 1").fetchone()[0])
marks = {str(p.relative_to(room.ROOT)): state["matrix"][i] for i, p in room.FILES.items() if i in state["matrix"]}
data = {}

def clean(run, lines=None, takes=None):
    rows = []
    for p in sorted((RUNS / run).glob("*/*.score.json")):
        if lines and (p.parent.name not in lines or p.name.split(".")[0] not in takes):
            continue
        rows.append(not faults(json.loads(p.read_text())))
    return sum(rows), len(rows)

def save(fig, name):
    fig.tight_layout(); fig.savefig(OUT / f"{name}.svg", facecolor="white"); plt.close(fig)

def rates(name, items, colors, height):
    fig, ax = plt.subplots(figsize=(7.4, height))
    vals = [clean(r) for r, _ in items]
    pct = [100 * a / b for a, b in vals]
    ax.barh([l for _, l in items], pct, color=colors)
    for i, (p, (a, b)) in enumerate(zip(pct, vals)):
        ax.text(p + 1, i, f"{a}/{b}", va="center")
    ax.invert_yaxis(); ax.set_xlim(0, 112); ax.set_xticks(range(0, 101, 25))
    ax.set_xlabel("takes with no fault found by the automated screen (%)")
    data[name] = {r: v for (r, _), v in zip(items, vals)}
    save(fig, name)

rates("models", [("ge-v41", "version 4.1 (0.6B, retries)"), ("ge-06-base", "Qwen 0.6B, first try"),
                 ("ge-17-base", "Qwen 1.7B, first try"), ("ge-f5-s085", "F5-TTS, speed 0.85"),
                 ("ge-f5-s07", "F5-TTS, speed 0.7")], [PURPLE, BLUE, BLUE, ORANGE, ORANGE], 2.8)
rates("sampling", [("ge-06-base", "defaults"), ("ge-06-t07", "temperature 0.7"), ("ge-06-t05", "temperature 0.5"),
                   ("ge-06-subt05", "sub-talker 0.5"), ("ge-06-rep11", "repetition penalty 1.15"),
                   ("ge-06-xvec", "speaker vector only"), ("ge-06-split", "split at commas (long lines)"),
                   ("ge-06-xvec-rep11-split", "vector + penalty 1.1 + split")], [BLUE] * 8, 3.6)

def stacked(ax, labels, counts):
    left = [0] * len(labels)
    for key, color in (("best", GREEN), ("ok", BLUE), ("bad", RED)):
        v = [c[key] for c in counts]
        ax.barh(labels, v, left=left, color=color, label={"ok": "good"}.get(key, key))
        left = [a + b for a, b in zip(left, v)]

lines = ["a-controller", "c-meeting", "ls-one-thing", "m-pizza"]; takes = ["take1", "take2", "take3"]
sets = sorted({p.name for p in RUNS.glob("ge-17-ref-*") if "@" not in p.name},
              key=lambda r: -clean(r, lines, takes)[0])
vals = [clean(r, lines, takes) for r in sets]
cnt = [collections.Counter(v for f, v in marks.items() if f.split("/")[2].split("@")[0] == r) for r in sets]
labels = [r.replace("ge-17-ref-", "") for r in sets]
fig, (a, b) = plt.subplots(1, 2, figsize=(9, 6.2), sharey=True)
a.barh(labels, [v[0] for v in vals], color=PURPLE); a.invert_yaxis(); a.set_xlim(0, 12)
a.set_title("screen: clean of 12 matched takes", fontsize=10)
stacked(b, labels, cnt); b.set_title("listener marks (all processing)", fontsize=10); b.legend(frameon=False)
data["refs"] = {r: dict(clean=v, marks=dict(c)) for r, v, c in zip(labels, vals, cnt)}
save(fig, "refs")

chains = [("dry", "no effects"), ("growl", "growl chain"), ("stack", "stack chain")]
cnt = [collections.Counter(v for f, v in marks.items()
       if "-ref-" in f and (f.split("/")[2].partition("@")[2] or "dry") == c) for c, _ in chains]
fig, ax = plt.subplots(figsize=(7.4, 2.2)); stacked(ax, [l for _, l in chains], cnt)
ax.invert_yaxis(); ax.set_xlabel("marked takes"); ax.legend(frameon=False, loc="center left", bbox_to_anchor=(1, 0.5))
data["effects"] = {c: dict(x) for (c, _), x in zip(chains, cnt)}
save(fig, "effects")

agree = {m: collections.Counter() for m in ("best", "ok", "bad")}
for f, m in marks.items():
    p = Path(f).with_suffix(".score.json")
    if "@" not in f and p.exists():
        agree[m]["fault" if faults(json.loads(p.read_text())) else "clean"] += 1
fig, ax = plt.subplots(figsize=(7.4, 2.2))
names = ["best", "good", "bad"]; left = [0] * 3
for key, color, label in (("clean", GREEN, "screen: no fault"), ("fault", ORANGE, "screen: fault")):
    v = [agree[m][key] for m in ("best", "ok", "bad")]
    ax.barh(names, v, left=left, color=color, label=label)
    for i, x in enumerate(v):
        if x: ax.text(left[i] + x / 2, i, str(x), ha="center", va="center", color="white")
    left = [l + x for l, x in zip(left, v)]
ax.invert_yaxis(); ax.set_xlabel("marked dry takes"); ax.set_ylabel("listener"); ax.legend(frameon=False)
data["agree"] = {k: dict(v) for k, v in agree.items()}
data["total_marks"] = dict(collections.Counter(marks.values()))
save(fig, "agree")
print(json.dumps(data, indent=1))
