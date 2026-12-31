import json, sqlite3, sys
import librosa, numpy as np
from common import ROOT, RUNS
sys.path.insert(0, str(ROOT))
for n in range(1, 13):
    d = ROOT / f"movie/{n:02d}"
    y, sr = librosa.load(d / "film.wav", sr=24000)
    f0, _, _ = librosa.pyin(y, fmin=50, fmax=300, sr=sr, hop_length=240)
    print(f"{n:02d} {len(y)/sr:4.1f}s f0 {np.nanmedian(f0):5.0f} p90 {np.nanpercentile(f0, 90):5.0f}  {(d/'line.txt').read_text().strip()}")
import room
s = json.loads(sqlite3.connect(ROOT / "private/room.sqlite").execute("select body from revisions order by id desc limit 1").fetchone()[0])
paths = {}
room.catalog(); paths = room.FILES
rows = {}
for uid, mark in s.get("matrix", {}).items():
    p = paths.get(uid)
    if not p or "ge-17-ref" not in str(p):
        continue
    y, sr = librosa.load(p, sr=24000)
    f0, _, _ = librosa.pyin(y, fmin=50, fmax=300, sr=sr, hop_length=240)
    r = json.loads(p.with_suffix(".score.json").read_text())
    rows.setdefault(mark, []).append((np.nanmedian(f0), np.nanpercentile(f0, 90), r["clear_share"], r["high_share"], r["bright"], r["similarity"]))
for k, v in rows.items():
    print(k, len(v), "f0,p90,clear,high,bright,sim", np.round(np.median(v, axis=0), 3))
    for x in v:
        print("    ", np.round(x, 3))
