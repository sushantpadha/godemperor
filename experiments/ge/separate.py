"""Strip music and effects from film clips with Demucs. Writes private/clean/NN.wav."""
import librosa, soundfile as sf, torch
from demucs.apply import apply_model
from demucs.pretrained import get_model
from common import ROOT

out = ROOT / "private" / "clean"
out.mkdir(parents=True, exist_ok=True)
model = get_model("htdemucs").cuda().eval()
for n in ("02", "04", "05", "08", "09"):
    path = out / f"{n}.wav"
    if path.exists():
        continue
    y, _ = librosa.load(ROOT / f"movie/{n}/film.wav", sr=model.samplerate, mono=False)
    y = torch.tensor(y).reshape(-1, y.shape[-1]).repeat(2, 1)[:2]
    mean, std = y.mean(), y.std()
    with torch.inference_mode():
        stems = apply_model(model, ((y - mean) / std)[None], device="cuda", shifts=4)[0]
    voice = (stems[model.sources.index("vocals")] * std + mean).mean(0).cpu().numpy()
    sf.write(path, librosa.resample(voice, orig_sr=model.samplerate, target_sr=24000), 24000, subtype="PCM_24")
    print(n, "cleaned")
