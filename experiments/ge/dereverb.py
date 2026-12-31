"""Remove film reverb from the reference clips. Writes private/dereverb/NN.wav. Runs on CPU.

    CUDA_VISIBLE_DEVICES= ../envs/clean/bin/python experiments/ge/dereverb.py
"""
from pathlib import Path
import shutil, tempfile

import librosa
import soundfile as sf
from audio_separator.separator import Separator

from common import ROOT

out = ROOT / "private" / "dereverb"
out.mkdir(parents=True, exist_ok=True)
work = Path(tempfile.mkdtemp())
sep = Separator(output_dir=str(work), model_file_dir="/mnt/data/models/audio-separator", output_single_stem="noreverb")
sep.load_model("dereverb_mel_band_roformer_anvuew_sdr_19.1729.ckpt")
for n in ("02", "04", "05", "08", "09"):
    if (out / f"{n}.wav").exists():
        continue
    made = sep.separate(str(ROOT / f"movie/{n}/film.wav"))
    y, _ = librosa.load(work / made[0], sr=24000)
    sf.write(out / f"{n}.wav", y, 24000, subtype="PCM_24")
    print(n, "dereverbed", flush=True)
shutil.rmtree(work)
