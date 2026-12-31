import hashlib
import json
import mimetypes
import os
import re
import shutil
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
HOME = Path(os.environ.get("ROOM_DATA", ROOT / "private"))
DB = HOME / "room.sqlite"
FILES = {}


def catalog():
    alignment = HOME / "alignment.json"
    timings = (
        {row["id"]: row for row in json.loads(alignment.read_text())}
        if alignment.exists()
        else {}
    )
    lines = {}
    for base in ["movie", "examples", "temp", "tests/recordings", "private/runs"]:
        for p in sorted((ROOT / base).rglob("*")):
            if (
                p.suffix.lower() not in {".mp3", ".wav", ".flac", ".m4a", ".ogg"}
                or p.is_symlink()
            ):
                continue
            folder = p.parent
            line = str(folder.relative_to(ROOT))
            if base == "private/runs":
                line = "movie/" + folder.name if folder.name.isdigit() else folder.name
            if base == "tests/recordings":
                line += "/" + p.stem
            transcript = folder / "line.txt"
            title = transcript.read_text().strip() if transcript.exists() else line
            item = lines.setdefault(line, {"id": line, "text": title, "takes": []})
            tag = str(p.relative_to(ROOT))
            uid = hashlib.sha256(tag.encode() + p.read_bytes()).hexdigest()[:20]
            FILES[uid] = p
            original = p.name == "film.wav"
            label = "Original" if original else p.stem
            if base == "private/runs":
                label = folder.parent.name + " / " + label
            take = {
                "id": uid,
                "label": label,
                "original": original,
                "film": base == "movie",
                "url": "/audio/" + uid,
            }
            if (
                base == "movie"
                and folder.name in timings
                and (original or p.name == "v4.1.mp3")
            ):
                data = timings[folder.name]["film" if original else "ours"]
                take["words"] = [
                    {"word": w, "start": s, "end": e} for w, s, e in data["words"]
                ]
            details = p.with_suffix(".review.json")
            if base == "private/runs" and details.is_file():
                info = json.loads(details.read_text())
                take["film"] = info.get("film", False)
                take["words"] = info.get("words", [])
                take["note"] = info.get("note", "")
            item["takes"].append(take)
    for item in lines.values():
        item["takes"].sort(
            key=lambda t: (
                t["original"],
                "/runs/" in str(FILES[t["id"]]),
                FILES[t["id"]].stat().st_mtime,
            ),
            reverse=True,
        )
    return list(lines.values())


def initial(lines):
    req = []
    for group, entries in json.loads((ROOT / "criteria.json").read_text()).items():
        for line, text in entries:
            req.append(
                {
                    "id": f"draft-{len(req)}",
                    "text": text,
                    "group": group,
                    "line": "movie/" + line if line else "",
                    "approved": False,
                }
            )
    return {
        "order": [],
        "schema": 2,
        "reviews": {},
        "requirements": req,
        "queue": [],
        "cursor": 0,
    }


def snapshot(revision=None):
    lines = catalog()
    with sqlite3.connect(DB) as db:
        row = db.execute(
            "select id, body from revisions where id=coalesce(?,(select max(id) from revisions))",
            (revision,),
        ).fetchone()
    state = json.loads(row[1]) if row else initial(lines)
    for line in lines:
        if line["id"] not in state["order"]:
            state["order"].append(line["id"])
    return {"lines": lines, "state": state, "revision": row[0] if row else 0}


class Handler(BaseHTTPRequestHandler):
    def reply(self, value, status=200, mime="application/json", extra=None):
        body = value if isinstance(value, bytes) else json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        host = self.headers.get("Host")
        return (
            host
            in [f"{h}:{self.server.server_port}" for h in ("localhost", "127.0.0.1")]
            and self.headers.get("Origin", "http://" + host) == "http://" + host
        )

    def do_GET(self):
        if not self.allowed():
            return self.send_error(403)
        url = urlsplit(self.path).path
        if url == "/api":
            return self.reply(snapshot())
        if re.fullmatch(r"/history/\d+", url):
            return self.reply(snapshot(int(url.split("/")[-1])))
        if url == "/history":
            with sqlite3.connect(DB) as db:
                return self.reply(
                    db.execute(
                        "select id,created from revisions order by id desc"
                    ).fetchall()
                )
        static = {
            "/": "index.html",
            "/web/app.js": "app.js",
            "/tools.js": "tools.js",
            "/matrix": "matrix.html",
            "/web/matrix.js": "matrix.js",
            "/web/style.css": "style.css",
        }
        if url in static:
            path = ROOT / "web" / static[url]
        elif url.startswith("/audio/") and url[7:] in FILES:
            path = FILES[url[7:]]
        else:
            return self.send_error(404)
        data = path.read_bytes()
        mime = mimetypes.guess_type(path)[0]
        match = re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
        if match:
            start, end = match.groups()
            start, end = int(start), min(int(end or len(data) - 1), len(data) - 1)
            if start > end:
                return self.send_error(416)
            return self.reply(
                data[start : end + 1],
                206,
                mime,
                {"Content-Range": f"bytes {start}-{end}/{len(data)}"},
            )
        self.reply(data, 200, mime, {"Accept-Ranges": "bytes"})

    def do_POST(self):
        if not self.allowed() or self.headers.get_content_type() != "application/json":
            return self.send_error(403)
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 10000000:
                return self.send_error(413)
            obj = json.loads(self.rfile.read(size))
            if self.path == "/favorite":
                src = FILES[obj["id"]]
                dest = HOME / "favorites" / (obj["id"] + "-" + src.name)
                if not dest.exists():
                    shutil.copyfile(src, dest)
                return self.reply({"saved": dest.name})
            if self.path != "/api":
                return self.send_error(404)
            state = obj["state"]
            if state.get("schema") != 2 or any(
                not isinstance(state[k], type(v)) for k, v in initial([]).items()
            ):
                return self.send_error(400)
            with sqlite3.connect(DB) as db:
                db.execute("begin immediate")
                current = db.execute(
                    "select coalesce(max(id),0) from revisions"
                ).fetchone()[0]
                if obj["revision"] != current:
                    return self.reply({"revision": current}, 409)
                revision = db.execute(
                    "insert into revisions(body) values (?)", (json.dumps(state),)
                ).lastrowid
            self.reply({"revision": revision})
        except (KeyError, ValueError, TypeError):
            self.send_error(400)


if __name__ == "__main__":
    (HOME / "favorites").mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB) as db:
        db.execute(
            "create table if not exists revisions(id integer primary key, created text default current_timestamp, body text)"
        )
    port = int(os.environ.get("ROOM_PORT", "8765"))
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"http://127.0.0.1:{server.server_port}", flush=True)
    server.serve_forever()
