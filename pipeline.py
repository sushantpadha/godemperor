"""Render dialogue in Doom's voice. Use load to keep the model on the GPU."""

import argparse
import contextlib
import fcntl
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
import traceback
from multiprocessing.connection import Client, Listener
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "experiments"))

VERSION = "5.1"
MODEL = "Qwen/Qwen3-TTS-12Hz-1.7B-Base"
MODEL_DIR = Path("/mnt/data/models") / MODEL.split("/")[-1]
RATE = 24000
BEAT_SECONDS = 0.7
REFS = ("04", "05", "09")
FILM_REFS = {
    "04": ("07", "05", "09"),
    "05": ("04", "09", "02"),
    "09": ("04", "08", "02"),
}


def generate(model, voice, phrase, count):
    import torch

    try:
        wavs, rate = model.generate_voice_clone(
            text=[phrase] * count,
            language=["English"] * count,
            voice_clone_prompt=voice * count,
            max_new_tokens=max(180, len(phrase) * 5),
        )
    except torch.OutOfMemoryError:
        if count == 1:
            raise
    else:
        if rate != RATE:
            raise ValueError(f"Expected {RATE} Hz from the model, got {rate} Hz")
        return wavs

    torch.cuda.empty_cache()
    half = count // 2
    return generate(model, voice, phrase, half) + generate(model, voice, phrase, count - half)


def line_folder(base, text):
    """Name the folder as v4.1 does, so both versions of a line sit side by side."""
    from alignment import spoken

    words = re.findall(r"[a-z0-9]+", text.lower().replace("'", ""))
    transcript = spoken(text.replace("|", " "))
    name, n = "-".join(words[:6]) or "line", 1
    while True:
        path = base / (name if n == 1 else f"{name}-{n}")
        saved = path / "line.txt"
        if not saved.exists() or spoken(saved.read_text().replace("|", " ")) == transcript:
            return path
        n += 1


def save(path, audio, heard):
    import soundfile as sf

    subtype = "PCM_24" if path.suffix == ".wav" else "MPEG_LAYER_III"
    sf.write(path, audio, RATE, subtype=subtype)
    path.with_suffix(".review.json").write_text(json.dumps(heard, indent=2))


def render(argv, model=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("lines", nargs="*", help="lines of dialogue. Use | to force a pause.")
    parser.add_argument("--movie", help="film line number, or all")
    parser.add_argument("--temp", action="store_true", help="write to temp/")
    parser.add_argument(
        "-f", "--format", type=lambda value: value.removeprefix("."),
        choices=("wav", "mp3"), default="mp3", help="audio format (default: mp3)",
    )
    parser.add_argument("--takes", type=int, default=3)
    parser.add_argument("--seed", type=int, default=101)
    parser.add_argument("--version", action="version", version=f"pipeline version {VERSION}")
    args = parser.parse_args(argv)
    if bool(args.lines) == bool(args.movie):
        parser.error("give either lines or --movie")
    if args.takes < 1:
        parser.error("--takes must be at least 1")

    import librosa
    import numpy as np
    import torch
    from alignment import Aligner, spoken
    from film import prompt

    run = ROOT / "private" / "runs" / f"v{VERSION}-{time.time_ns()}"
    jobs = []
    if args.movie:
        numbers = (
            sorted(p.parent.name for p in (ROOT / "movie").glob("??/line.txt"))
            if args.movie == "all"
            else [args.movie.zfill(2)]
        )
        for n in numbers:
            text = (ROOT / "movie" / n / "line.txt").read_text().strip()
            jobs.append((n, text, ROOT / "temp" / n if args.temp else run / n))
    else:
        for text in args.lines:
            base = ROOT / ("temp" if args.temp else "examples")
            jobs.append((None, text, base))
    planned = []
    for number, text, folder in jobs:
        try:
            phrases = [part for part in map(str.strip, text.split("|")) if spoken(part)]
        except ValueError as error:
            parser.error(str(error))
        if not phrases:
            parser.error(f"no words in {text!r}")
        planned.append((number, text, phrases, folder if number else line_folder(folder, text)))

    if model is None:
        model, _ = load_model(MODEL, MODEL_DIR)
    if model.model.tts_model_size != "1b7":
        parser.error("v5.1 requires Qwen 1.7B")
    beat = np.zeros(round(BEAT_SECONDS * RATE), dtype=np.float32)
    judge = Aligner()
    prompts = {}
    for number, text, phrases, folder in planned:
        refs = FILM_REFS.get(number, REFS)
        if refs not in prompts:
            prompts[refs] = prompt(model, refs)
        torch.manual_seed(args.seed)
        columns = [generate(model, prompts[refs], phrase, args.takes) for phrase in phrases]
        transcript = " ".join(phrases)
        takes = []
        for wavs in zip(*columns, strict=True):
            parts = []
            for wav in wavs:
                if parts:
                    parts.append(beat)
                audio, _ = librosa.effects.trim(wav, top_db=31, frame_length=480, hop_length=240)
                parts.append(audio)
            audio = np.concatenate(parts)
            takes.append((judge.listen(audio, transcript), audio))
        takes.sort(key=lambda t: t[0]["error"])

        folder.mkdir(parents=True, exist_ok=True)
        if not (folder / "line.txt").exists():
            (folder / "line.txt").write_text(text + "\n")
        existing = (
            re.fullmatch(rf"v{re.escape(VERSION)}-(\d+)\.(?:mp3|wav|review\.json)", path.name)
            for path in folder.iterdir()
        )
        start = max((int(match[1]) for match in existing if match), default=0) + 1
        for i, (heard, audio) in enumerate(takes, start):
            heard.update(version=VERSION, model=MODEL, refs=refs, seed=args.seed, text=text)
            path = folder / f"v{VERSION}-{i}.{args.format}"
            save(path, audio, heard)
            print(f"{path.relative_to(ROOT)}  error {heard['error']}  {heard['heard']}")

STABLE_VERSION = f"v{VERSION}"
LEGACY_VERSION = "v4.1"
LEGACY_ROOT = ROOT.parent / "v4.1"
VERSIONS = (STABLE_VERSION, LEGACY_VERSION)
ALIASES = {"v5": STABLE_VERSION, **{version: version for version in VERSIONS}}
PYTHON = ROOT / ".venv/bin/python"
RUNTIME = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / f"godemperor-{os.getuid()}"
SOCKET = RUNTIME / "pipeline.sock"
LOG = RUNTIME / "pipeline.log"


def load_model(repo, local):
    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

    import torch
    from film import Qwen3TTSModel, snapshot_download

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable. Check the GPU environment.")
    weights = str(local) if local.is_dir() else snapshot_download(repo, local_files_only=True)
    model = Qwen3TTSModel.from_pretrained(
        weights, device_map="cuda:0", dtype=torch.bfloat16, attn_implementation="sdpa"
    )
    return model, weights


def loaded_recipe(version):
    import torch

    if version == STABLE_VERSION:
        model, weights = load_model(MODEL, MODEL_DIR)
        details = (
            "God-emperor mode. Deadpan voice in progress. "
            f"Default reference clips: {', '.join(REFS)}. "
            "Film lines can use their own references."
        )

        def run(args):
            render(args, model)

    else:
        spec = importlib.util.spec_from_file_location("legacy_pipeline", LEGACY_ROOT / "pipeline.py")
        legacy = importlib.util.module_from_spec(spec)
        sys.path.insert(0, str(LEGACY_ROOT))
        spec.loader.exec_module(legacy)
        model, weights = load_model(legacy.MODEL, MODEL_DIR.parent / legacy.MODEL.rsplit("/", 1)[-1])
        refs = json.loads((LEGACY_ROOT / "voice.json").read_text())["reference"]
        details = f"Frozen baseline. Reference clips: {', '.join(refs)}."

        def run(args):
            from film import Qwen3TTSModel

            with patch.object(Qwen3TTSModel, "from_pretrained", return_value=model):
                with patch.object(sys, "argv", ["pipeline.py", *args]):
                    legacy.main()

    info = (
        f"{version} | {details}\n"
        f"Weights: {weights}\n"
        f"Device: cuda:0 ({torch.cuda.get_device_name()}) | bfloat16 | SDPA | PID {os.getpid()}\n"
        f"Log: {LOG}"
    )
    return run, info


class Reply:
    def __init__(self, conn):
        self.conn = conn

    def write(self, text):
        self.conn.send(("out", text))
        return len(text)

    def flush(self):
        pass


def serve(version):
    run, info = loaded_recipe(version)
    with Listener(str(SOCKET), family="AF_UNIX") as listener:
        while True:
            with listener.accept() as conn:
                try:
                    command, args = conn.recv()
                    if command == "status":
                        conn.send((version, info))
                    elif command == "unload":
                        listener.close()
                        conn.send(("done", 0))
                        return
                    elif command == "run":
                        out = Reply(conn)
                        code = 0
                        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                            try:
                                run(args)
                            except SystemExit as stop:
                                code = stop.code
                                if not isinstance(code, int):
                                    if code:
                                        print(code)
                                    code = int(bool(code))
                            except Exception:
                                traceback.print_exc()
                                code = 1
                        conn.send(("done", code))
                except (EOFError, OSError):
                    pass


def loaded():
    try:
        conn = Client(str(SOCKET), family="AF_UNIX")
    except (FileNotFoundError, ConnectionRefusedError):
        return None, None
    with conn:
        conn.send(("status", ()))
        return conn.recv()


def send(command, args=()):
    with Client(str(SOCKET), family="AF_UNIX") as conn:
        conn.send((command, args))
        while True:
            kind, value = conn.recv()
            if kind == "done":
                return value
            print(value, end="", flush=True)


def load(version):
    if version == LEGACY_VERSION and not (LEGACY_ROOT / "pipeline.py").is_file():
        sys.exit(f"Restore the {version} baseline at {LEGACY_ROOT}. See docs/development.md.")
    SOCKET.unlink(missing_ok=True)
    start = time.monotonic()
    with LOG.open("w") as out:
        child = subprocess.Popen(
            [str(PYTHON if PYTHON.is_file() else sys.executable), "-u", __file__, "_serve", version],
            stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
            start_new_session=True, cwd=ROOT,
        )
    ready = False
    try:
        while child.poll() is None and time.monotonic() - start < 180:
            if (info := loaded()[1]) is not None:
                ready = True
                print(f"Loaded in {time.monotonic() - start:.1f}s\n{info}")
                return 0
            time.sleep(0.25)
    finally:
        if not ready:
            child.kill()
            child.wait()
    sys.exit(f"{version} failed to load. See {LOG}\n{LOG.read_text()[-2000:]}")


def main(argv):
    command = "run"
    explicit_run = argv[:1] == ["run"]
    if argv and argv[0] in {"load", "run", "unload", "status", "_serve"}:
        command, *argv = argv
    if command == "_serve":
        return serve(argv[0])

    if argv == ["--help"] and command == "run" and not explicit_run:
        print(f"Commands: load [VERSION], run [VERSION], unload, status. Default: {STABLE_VERSION}.\n")
        return render(argv)

    if command == "unload" and argv == ["all"]:
        argv = []
    version = ALIASES.get(argv[0]) if argv and command != "status" else None
    if version:
        argv = argv[1:]
    if command != "run" and argv:
        sys.exit(f"Usage: pipeline.py {command}" + (" [v5.1|v4.1]" if command != "status" else ""))

    RUNTIME.mkdir(mode=0o700, exist_ok=True)
    if RUNTIME.is_symlink() or RUNTIME.stat().st_uid != os.getuid() or RUNTIME.stat().st_mode & 0o077:
        sys.exit(f"Pipeline runtime directory must be private: {RUNTIME}")

    with (RUNTIME / "lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        current, info = loaded()
        if command == "status":
            print(info or f"No model loaded. Default: {STABLE_VERSION}")
            return 0
        if command == "unload":
            if current is None:
                print(f"{version or 'Pipeline'} is not loaded")
                return 0
            if version and version != current:
                sys.exit(f"{current} is loaded. Use pipeline.py unload.")
            code = send("unload")
            print(f"{current} unloaded")
            return code
        version = version or (current if command == "run" else None) or STABLE_VERSION
        if current and version != current:
            sys.exit(f"{current} is loaded. Unload it before selecting {version}.")
        if command == "load":
            if current:
                print(info)
                return 0
            return load(version)
        if current:
            return send("run", argv)
        if version == LEGACY_VERSION:
            if not (LEGACY_ROOT / "pipeline.py").is_file():
                sys.exit(f"Restore the {version} baseline at {LEGACY_ROOT}. See docs/development.md.")
            return subprocess.call([sys.executable, str(LEGACY_ROOT / "pipeline.py"), *argv], cwd=LEGACY_ROOT)
        return render(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
