"""Keep a version's voice model on the GPU between renders.

    python3 worker.py load v5              # or v4.1
    python3 worker.py run v5 --movie 05    # the arguments go to that version's pipeline.py
    python3 worker.py unload v5            # or all
    python3 worker.py status
"""

import contextlib
import importlib
import os
import subprocess
import sys
import time
import traceback
from multiprocessing.connection import Client, Listener
from pathlib import Path

VERSIONS = Path(__file__).resolve().parent.parent
RUNTIME = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp"))


def address(version):
    return str(RUNTIME / f"godemperor-{version}.sock")


def connect(version):
    try:
        return Client(address(version), family="AF_UNIX")
    except OSError:
        return None


class Reply:
    """Stands in for stdout and sends what the pipeline prints to the caller."""

    def __init__(self, conn):
        self.conn = conn

    def write(self, text):
        self.conn.send(("out", text))
        return len(text)

    def flush(self):
        pass


def serve(version):
    root = VERSIONS / version
    os.chdir(root)
    sys.path[0] = str(root)
    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
    import torch
    from huggingface_hub import snapshot_download
    from qwen_tts import Qwen3TTSModel

    pipeline = importlib.import_module("pipeline")
    weights = snapshot_download("Qwen/Qwen3-TTS-12Hz-0.6B-Base", local_files_only=True)
    model = Qwen3TTSModel.from_pretrained(
        weights, device_map="cuda:0", dtype=torch.bfloat16, attn_implementation="sdpa"
    )
    Qwen3TTSModel.from_pretrained = lambda *args, **kwargs: model
    Path(address(version)).unlink(missing_ok=True)
    with Listener(address(version), family="AF_UNIX") as listener:
        while True:
            with listener.accept() as conn:
                try:
                    command, args = conn.recv()
                    if command == "unload":
                        conn.send(("done", 0))
                        return
                    if command == "run":
                        out = Reply(conn)
                        code = 0
                        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                            try:
                                # Reload so edits to pipeline.py apply without loading again.
                                pipeline = importlib.reload(pipeline)
                                sys.argv = ["pipeline.py", *args]
                                pipeline.main()
                            except SystemExit as stop:
                                code = stop.code if isinstance(stop.code, int) else int(bool(stop.code))
                            except Exception:
                                traceback.print_exc()
                                code = 1
                        conn.send(("done", code))
                except (EOFError, OSError):
                    pass  # The caller went away.


def load(version):
    if conn := connect(version):
        conn.send(("ping", []))
        conn.close()
        print(f"{version} is already loaded")
        return 0
    log = RUNTIME / f"godemperor-{version}.log"
    with log.open("w") as out:
        child = subprocess.Popen(
            [str(VERSIONS / ".venv/bin/python"), __file__, "_serve", version],
            stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
            start_new_session=True,
        )
    start = time.monotonic()
    while child.poll() is None and time.monotonic() - start < 180:
        if conn := connect(version):
            conn.send(("ping", []))
            conn.close()
            print(f"{version} loaded in {time.monotonic() - start:.0f}s, pid {child.pid}")
            return 0
        time.sleep(0.5)
    child.kill()
    print(f"{version} failed to load:\n{log.read_text()[-2000:]}")
    return 1


def send(version, command, args=()):
    conn = connect(version)
    if not conn:
        print(f"{version} is not loaded")
        return 1
    with conn:
        conn.send((command, list(args)))
        while True:
            kind, value = conn.recv()
            if kind == "done":
                return value
            print(value, end="", flush=True)


def main():
    command, *rest = sys.argv[1:] or ["help"]
    if command == "status":
        for v in ("v4.1", "v5"):
            conn = connect(v)
            if conn:
                conn.send(("ping", []))
                conn.close()
            print(v, "loaded" if conn else "not loaded")
        return 0
    if command == "unload" and rest == ["all"]:
        for v in ("v4.1", "v5"):
            if conn := connect(v):
                conn.close()
                send(v, "unload")
                print(f"{v} unloaded")
        return 0
    if not rest or rest[0] not in ("v4.1", "v5"):
        print(__doc__)
        return 2
    version, args = rest[0], rest[1:]
    if command == "load":
        return load(version)
    if command == "_serve":
        return serve(version)
    if command in ("run", "unload"):
        code = send(version, command, args)
        if command == "unload" and code == 0:
            print(f"{version} unloaded")
        return code
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
