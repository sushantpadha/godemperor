"""Render matched first attempts for one condition file.

    python gen.py conditions.json
Each condition: {"run", "model", "refs": [...], "sampling": {...}, "takes", "seed", "lines": "dev"|[slugs],
"split": null|"comma", "xvec": false, "text": {slug: respelling}}
"""
import json, re, sys, time

import numpy as np
import soundfile as sf
import torch

import refs
from common import LINES, MODELS, RATE, all_lines, free_name, line_dir
from qwen_tts import Qwen3TTSModel


def syllables(text):
    return sum(max(1, len(re.findall(r"[aeiouy]+", w.lower()))) for w in re.findall(r"[A-Za-z']+", text))


def phrases(text, mode):
    """Split at sentence ends, or also at commas that leave at least six syllables each side."""
    if not mode:
        return [(text, 0)]
    parts = re.split(r"(?<=[.!?])\s+" if mode == "sentence" else r"(?<=[.!?,;:])\s+", text)
    out = []
    for part in parts:
        if out and (syllables(out[-1]) < 6 or syllables(part) < 4):
            out[-1] += " " + part
        else:
            out.append(part)
    return [(p, 0.7 if re.search(r"[.!?]$", p) else 0.3) for p in out]


def trim(y):
    level = np.array([np.sqrt(np.mean(y[i:i + 240] ** 2)) for i in range(0, len(y), 240)])
    loud = np.flatnonzero(level > np.percentile(level, 95) * 0.05)
    return y[max(0, loud[0] * 240 - 1200): loud[-1] * 240 + 4800] if len(loud) else y


def batch(model, part, n, prompt, sampling):
    """Render n takes at once, halving the batch if the card runs out."""
    try:
        return model.generate_voice_clone(
            text=[part] * n, language=["English"] * n, voice_clone_prompt=prompt * n,
            max_new_tokens=45 + 7 * syllables(part), **sampling)[0]
    except torch.OutOfMemoryError:
        if n == 1:
            raise
    torch.cuda.empty_cache()
    return batch(model, part, n // 2, prompt, sampling) + batch(model, part, n - n // 2, prompt, sampling)


def main():
    conditions = json.loads(open(sys.argv[1]).read())
    loaded, model = None, None
    for c in conditions:
        if c["model"] != loaded:
            model = None
            torch.cuda.empty_cache()
            model = Qwen3TTSModel.from_pretrained(MODELS.get(c["model"], c["model"]), device_map="cuda:0",
                                                  dtype=torch.bfloat16, attn_implementation="sdpa")
            loaded = c["model"]
        cache = {}
        slugs = list(LINES[c["lines"]]) if isinstance(c["lines"], str) else c["lines"]
        for slug in slugs:
            text = all_lines()[slug][1]
            names = list(c["refs"])
            # Pronunciation references join only the lines that contain the word.
            for word, extra in c.get("word_refs", {}).items():
                if word.lower() in text.lower():
                    names.append(extra)
            key = tuple(names)
            if key not in cache:
                audio, said = refs.build(names)
                cache[key] = model.create_voice_clone_prompt(
                    ref_audio=(audio, RATE), ref_text=said, x_vector_only_mode=c.get("xvec", False))
            say = c.get("text", {}).get(slug, text)
            folder = line_dir(f"ge-{c['run']}", slug)
            n = c.get("takes", 4)
            torch.manual_seed(c.get("seed", 101))
            torch.cuda.reset_peak_memory_stats()
            start = time.monotonic()
            columns = []
            for part, gap in phrases(say, c.get("split")):
                wavs = batch(model, part, n, cache[key], c.get("sampling", {}))
                columns.append([(trim(np.asarray(w, np.float32)), gap) for w in wavs])
            seconds = time.monotonic() - start
            peak = torch.cuda.max_memory_allocated() / 2**20
            for i in range(n):
                pieces = []
                for j, column in enumerate(columns):
                    y, gap = column[i]
                    y = y.copy()
                    if len(columns) > 1:
                        y *= 0.1 / (np.sqrt(np.mean(y[np.abs(y) > 0.015] ** 2)) + 1e-9)
                        y[:240] *= np.linspace(0, 1, 240)
                        y[-240:] *= np.linspace(1, 0, 240)
                    pieces.append(y)
                    if j < len(columns) - 1:
                        pieces.append(np.zeros(int(max(0, gap - 0.25) * RATE), np.float32))
                y = np.concatenate(pieces)
                y *= min(1, 0.92 / (np.abs(y).max() + 1e-9))
                out = free_name(folder, f"take{i + 1}")
                sf.write(out, y, RATE, subtype="PCM_24")
                out.with_suffix(".meta.json").write_text(json.dumps(dict(
                    condition=c, slug=slug, take=i, text=text, said=say, refs=names,
                    seconds=round(seconds / n, 2), peak_mb=round(peak), phrases=len(columns))))
            print(c["run"], slug, f"{seconds:.1f}s {peak:.0f}MB", flush=True)


if __name__ == "__main__":
    main()
