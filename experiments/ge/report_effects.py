"""Explanatory figures and audio: each mixB effect added in turn, spectra, and a sampling illustration.
Needs numpy, scipy, librosa, soundfile, matplotlib and ffmpeg. Run from the repo root."""
import subprocess, sys, tempfile
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, "experiments/ge")
import librosa, soundfile as sf
import fx, mix
from addons import breath, pitch

OUT, MEDIA = Path("private/reports/current/figures"), Path("private/reports/current/media")
OUT.mkdir(parents=True, exist_ok=True)
MEDIA.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family": "sans-serif", "font.size": 10, "svg.fonttype": "path",
                     "axes.spines.top": False, "axes.spines.right": False})
y = librosa.load("private/runs/ge-17-ref-040509/m-pizza/take1.wav", sr=24000)[0].astype(float)
target = fx.film_spectrum()
# The same order and settings as mix.py's mixB.
steps = {"grit": fx.grit(y, 0.15)}
steps["eq"] = mix.eq(steps["grit"], target, 5)
steps["pitch"] = pitch(steps["eq"], -0.5, "shifted")
steps["growl"] = mix.growl(steps["pitch"])
steps["breath"] = breath(steps["growl"], -24)
with tempfile.TemporaryDirectory() as tmp:
    for name, z in {"dry": y, **steps}.items():
        z = z * min(0.1 / fx.rms(z), 0.95 / np.abs(z).max())
        wav = Path(tmp) / f"{name}.wav"
        sf.write(wav, z, 24000)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-b:a", "80k", str(MEDIA / f"step-{name}.mp3")], check=True)

freqs = librosa.fft_frequencies(sr=24000, n_fft=fx.NFFT)
keep = (freqs >= 50) & (freqs <= 10000)
fig, ax = plt.subplots(figsize=(7.4, 3.4))
for label, s, color in (("film clips 04, 05, 09", target, "#2e9e6a"), ("dry take", fx.spectrum(y), "#2a78d6"),
                        ("with all mixB effects", fx.spectrum(steps["breath"]), "#e0703a")):
    ax.semilogx(freqs[keep], 10 * np.log10(s[keep] + 1e-12), label=label, color=color)
ax.set_xticks([50, 100, 200, 500, 1000, 2000, 5000, 10000], ["50", "100", "200", "500", "1k", "2k", "5k", "10k"])
ax.set_xlabel("frequency (Hz)"); ax.set_ylabel("share of energy (dB)")
ax.grid(alpha=.3, linestyle="--"); ax.legend(frameon=False)
fig.tight_layout(); fig.savefig(OUT / "spectrum.svg", facecolor="white"); plt.close(fig)

# Illustration only: invented scores for six possible next sounds.
logits = np.array([2.6, 2.0, 1.4, 0.6, -0.2, -1.0])
fig, axes = plt.subplots(1, 3, figsize=(7.4, 2.3), sharey=True)
for ax, t in zip(axes, (0.5, 0.9, 1.15)):
    p = np.exp(logits / t); p /= p.sum()
    ax.bar(list("ABCDEF"), p, color="#7a5cc7"); ax.set_title(f"temperature {t}", fontsize=10)
axes[0].set_ylabel("chance of being picked")
fig.tight_layout(); fig.savefig(OUT / "temperature.svg", facecolor="white")
