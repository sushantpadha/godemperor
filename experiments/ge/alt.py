"""First attempts from other models, on the same lines and seeds.

    ../../../envs/f5/bin/python alt.py f5
    ../../../envs/chatter/bin/python alt.py chatterbox
Run names: ge-<model>-<setting>. Run one at a time; both need the GPU.
"""
import json, os, sys, time

import numpy as np
import soundfile as sf
import torch

sys.dont_write_bytecode = True
import common
from common import LINES, RATE, free_name, line_dir
import refs


CLIPS = sys.argv[2].split(",") if len(sys.argv) > 2 else ["07", "04"]
TAG = "" if CLIPS == ["07", "04"] else "-ref" + "".join(CLIPS)


def reference():
    path = common.RUNS.parent / "experiments" / f"ge-ref-{''.join(CLIPS)}.wav"
    audio, text = refs.build(CLIPS)
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        sf.write(path, audio, RATE, subtype="PCM_24")
    return str(path), text


def f5():
    import torchaudio
    # torchaudio 2.9+ wants torchcodec for loading; soundfile reads our wavs.
    torchaudio.load = lambda p, *a, **k: (lambda y, sr: (torch.from_numpy(y.T), sr))(*sf.read(p, dtype="float32", always_2d=True))
    from f5_tts.api import F5TTS
    model = F5TTS(model="F5TTS_v1_Base", device="cuda",
                  ckpt_file="/mnt/data/models/F5-TTS/F5TTS_v1_Base/model_1250000.safetensors",
                  vocoder_local_path="/mnt/data/models/vocos-mel-24khz")
    path, text = reference()

    def run(line, seed, speed):
        wav, sr, _ = model.infer(path, text, line, seed=seed, speed=speed, show_info=lambda *a: None, progress=None)
        return wav, sr

    settings = {"s085": dict(speed=0.85), "s07": dict(speed=0.7), "s10": dict(speed=1.0)}
    wanted = os.environ.get("SETTINGS", "s085,s07").split(",")
    return run, {k: settings[k] for k in wanted}


def chatterbox():
    from chatterbox.tts import ChatterboxTTS
    model = ChatterboxTTS.from_pretrained(device="cuda")
    path, _ = reference()

    def run(line, seed, exaggeration, cfg):
        torch.manual_seed(seed)
        wav = model.generate(line, audio_prompt_path=path, exaggeration=exaggeration, cfg_weight=cfg, temperature=0.7)
        return wav.squeeze().cpu().numpy(), model.sr

    return run, {"e03": dict(exaggeration=0.3, cfg=0.3), "e05": dict(exaggeration=0.5, cfg=0.5)}


if __name__ == "__main__":
    name = sys.argv[1]
    run, settings = {"f5": f5, "chatterbox": chatterbox}[name]()
    for setting, kwargs in settings.items():
        for slug, (_, text) in LINES["dev"].items():
            folder = line_dir(f"ge-{name}-{setting}{TAG}", slug)
            for i in range(4):
                torch.cuda.reset_peak_memory_stats()
                start = time.monotonic()
                wav, sr = run(text, 101 + i, **kwargs)
                out = free_name(folder, f"take{i + 1}")
                sf.write(out, np.clip(wav, -1, 1), sr, subtype="PCM_24")
                out.with_suffix(".meta.json").write_text(json.dumps(dict(
                    model=name, setting=kwargs, seed=101 + i, text=text, seconds=round(time.monotonic() - start, 2),
                    peak_mb=round(torch.cuda.max_memory_allocated() / 2**20))))
            print(name, setting, slug, flush=True)
