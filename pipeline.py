"""Turn a line of dialogue into a checked recording in Doom's voice.

    .venv/bin/python pipeline.py "Bring me the red controller."   # examples/bring-me-.../v4.mp3
    .venv/bin/python pipeline.py --movie 05                       # movie/05/v4-2.mp3
    .venv/bin/python pipeline.py --temp "Just trying this."       # temp/

Run it again for another take. It never overwrites one. Plan the beats, render several takes of each phrase, let the judge pick one,
fix the pace, join the phrases and check the finished MP3.
"""
import argparse
import itertools
import json
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import numpy as np

from judge import RATE, Judge, brightness, levels, pace, read, register, speech, spoken, syllables

VERSION = "4"  # Raise this when a change to the code or voice.json changes the sound.
MODEL = "Qwen/Qwen3-TTS-12Hz-0.6B-Base"
ROOT = Path(__file__).resolve().parent
SHORT = {"Mr.": "Mister", "Mrs.": "Missus", "Ms.": "Miz", "Dr.": "Doctor", "St.": "Saint", "vs.": "versus"}
ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
        "fifteen sixteen seventeen eighteen nineteen").split()
# A gap after one of these would split words that belong together, as in "the | rice".
LEANING = set("""A AN THE OF TO IN ON AT BY FOR FROM WITH MY YOUR HIS HER ITS OUR THEIR I YOU HE SHE IT WE THEY
AND OR BUT IF AS THAT IS AM ARE WAS WERE BE HAS HAVE HAD DO DOES DID WILL SHALL MAY CAN MUST NOT NO""".split())
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()


def number(n):
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10 - 2] + ("-" + ONES[n % 10] if n % 10 else "")
    for size, name in ((10**6, "million"), (1000, "thousand"), (100, "hundred")):
        if n >= size:
            return f"{number(n // size)} {name}" + (f" {number(n % size)}" if n % size else "")


def normalise(text):
    """Write the line the way it is said, so the voice and the judge agree on the words."""
    text = " ".join(text.replace("\u2019", "'").split())
    for short, full in SHORT.items():
        text = re.sub(rf"\b{re.escape(short)}", full, text)
    text = re.sub(r"\b(\d{1,3}(?:,\d{3})+|\d{1,9})\b(?![.:/]\d)",
                  lambda m: number(int(m[0].replace(",", ""))), text)
    if re.search(r"\d", text):
        raise ValueError("Write times, decimals and codes as words")
    if not spoken(text):
        raise ValueError("The line has no words")
    return text


def plan(text, config):
    """Split a line into phrases. A | in the text forces a break."""
    parts = re.split(r"(?<=[.!?;:\u2026])[\"')]*\s+|\s*\|\s*|\s*[\u2014\u2013]\s*|\s+--?\s+", text)
    phrases = []
    for part in filter(spoken, parts):
        if phrases and sum(map(syllables, spoken(phrases[-1]))) < 2:
            phrases[-1] += " " + part  # A lone syllable renders badly by itself.
        else:
            phrases.append(part)
    gaps = config["gap_ms"]
    last = len(phrases) - 1
    return [dict(text=p, gap_ms=0 if i == last else gaps["between"] if i < last - 1 else
                 gaps["question"] if phrases[last].rstrip("\"')").endswith("?") else gaps["last"],
                 pace=config["pace"] * (config["last_phrase_pace"] if i == last and last else 1))
            for i, p in enumerate(phrases)]


def stretch(audio, tempo):
    if abs(tempo - 1) < .01:
        return audio
    data = subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-",
         "-af", f"atempo={tempo}", "-f", "f32le", "-"],
        input=np.asarray(audio, "<f4").tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(data, "<f4")


def faint(heard, config):
    """Letters the judge could not hear, in one flat list for the whole text."""
    return np.array([m < config["min_letter"] for w in heard["words"] for m in w["letters"]])


def smooth(clear_share, bright, config):
    """Doom growls. A clean, dull voice is the model falling back to an ordinary speaker."""
    return clear_share > config["max_clear_share"] or bright < config["min_bright_db"]


def space(audio, words, text, config):
    """Add small gaps after content words, where the voice already dips. Words keep their speed."""
    level, cuts = levels(audio), []
    marks = [w[-1] in ",;:" for w in re.split(r"[\s\-]+", text) if spoken(w)]
    for i, (word, following) in enumerate(zip(words, words[1:])):
        comma = marks[i] if len(marks) == len(words) else False
        if word["word"] in LEANING and not comma:
            continue
        a = max(0, int(word["end"] * 100) - 3)
        window = level[a:int(following["start"] * 100) + 3]
        if not len(window) or window.min() > config["word_dip_db"]:
            continue  # The words run together, so a gap here would cut into a sound.
        quiet = int((window < -26).sum()) * 10
        extra = config["comma_gap_ms" if comma else "word_gap_ms"] - quiet
        if extra > 20:
            cuts.append(((a + int(window.argmin())) * RATE // 100, extra * RATE // 1000))
    fade, parts, at = np.linspace(0, 1, RATE // 100), [], 0
    for cut, gap in cuts + [(len(audio), 0)]:
        part = np.array(audio[at:cut], dtype=float)
        if at and len(part) > len(fade):
            part[:len(fade)] *= fade
        if gap and len(part) > len(fade):
            part[-len(fade):] *= fade[::-1]
        parts += [part, np.zeros(gap)]
        at = cut
    return np.concatenate(parts), len(cuts)


def rank(takes, config):
    """Mark which takes pass and return them best first.

    When most takes miss the same letter, the judge is the likely culprit: a name
    it never learned or a silent letter. That letter is excused for this phrase
    and listed in the report.
    """
    weak = np.array([faint(t["heard"], config) for t in takes])
    enough = len(takes) > 3
    blind = weak.mean(0) > .5 if enough else np.zeros(weak.shape[1], bool)
    noises = [set(t["heard"]["extra"]) for t in takes]
    usual = {x for n in noises for x in n if enough and sum(x in m for m in noises) > len(takes) / 2}
    for take, row, noise in zip(takes, weak, noises):
        ratio = take["final_pace"] / take["target"]
        # Two or three syllables stretch naturally, so a short reveal may run slower.
        slowest = .5 if sum(syllables(w["word"]) for w in take["heard"]["words"]) < 4 else .8
        checks = {"unclear word": (row & ~blind).any(), "extra sound": noise - usual,
                  "high voice": take["high_share"] > config["max_high_share"],
                  "smooth voice": smooth(take["clear_share"], take["bright"], config),
                  "rising ending": take["ending"] > 1,
                  "different speaker": take["similarity"] < config["min_similarity"],
                  "cut off": take["cut_off"],
                  # Pace leaves silence out, so a take that stalls mid-phrase needs its own check.
                  "long silence": take["longest_pause_ms"] > config["max_inner_pause_ms"],
                  "pace": not slowest <= ratio <= 1.2}
        take["faults"] = [name for name, bad in checks.items() if bad]
        take["excused"] = dict(letters=[int(k) for k in np.flatnonzero(blind)], extra=sorted(usual))
        take["cost"] = float(len(take["faults"]) + 2 * abs(np.log(ratio)) + (1 - take["tempo"])
                             + 10 * (1 - take["similarity"]) + 3 * take["heard"]["error"] + take["high_share"] + 2 * take["clear_share"])
    return sorted(takes, key=lambda t: t["cost"])


class Performer:
    def __init__(self, config=None):
        import torch
        from huggingface_hub import snapshot_download
        from qwen_tts import Qwen3TTSModel

        if not torch.cuda.is_available():
            raise SystemExit("The voice model needs the GPU, and CUDA is unavailable. Check nvidia-smi.")
        try:
            weights = snapshot_download(MODEL, local_files_only=True)
        except FileNotFoundError:
            weights = snapshot_download(MODEL)
        self.config = config or json.loads((ROOT / "voice.json").read_text())
        self.torch, self.judge = torch, Judge()
        self.model = Qwen3TTSModel.from_pretrained(
            weights, device_map="cuda:0", dtype=torch.bfloat16, attn_implementation="sdpa")
        parts, words = [], []
        for name in self.config["reference"]:
            audio = self.trimmed(name)
            parts += [audio, np.zeros(RATE // 2, np.float32)]
            words.append(" ".join((ROOT / name).with_name("line.txt").read_text().split()))
        self.prompt = self.model.create_voice_clone_prompt(
            ref_audio=(np.concatenate(parts[:-1]), RATE), ref_text=" ".join(words))
        anchor = sum(self.voiceprint(self.trimmed(name)) for name in self.config["anchors"])
        self.anchor = anchor / np.linalg.norm(anchor)
        self.pool = ProcessPoolExecutor(6, get_context("spawn"))

    @staticmethod
    def trimmed(name):
        audio = read(ROOT / name)
        start, end, _ = speech(audio)
        return audio[int(max(0, start - .05) * RATE):int((end + .1) * RATE)]

    def voiceprint(self, audio):
        vector = self.model.model.extract_speaker_embedding(audio=np.array(audio, np.float32), sr=RATE)
        vector = vector.float().flatten().cpu().numpy()
        return vector / np.linalg.norm(vector)

    def generate(self, text, count, limit):
        try:
            return self.model.generate_voice_clone(
                text=[text] * count, language=["English"] * count,
                voice_clone_prompt=self.prompt * count, max_new_tokens=limit)[0]
        except self.torch.OutOfMemoryError:
            if count == 1:
                raise
        finally:
            self.torch.cuda.empty_cache()
        half = count // 2
        return self.generate(text, half, limit) + self.generate(text, count - half, limit)

    def takes(self, phrase, seed):
        words = spoken(phrase["text"])
        limit = 45 + 7 * sum(map(syllables, words))
        self.torch.manual_seed(seed)
        clips = self.generate(phrase["text"], self.config["takes_per_round"], limit)
        ready = []
        for i, clip in enumerate(clips):
            clip = np.asarray(clip, np.float32)
            try:
                heard = self.judge.listen(clip, phrase["text"])
                ready.append((i, clip, speech(clip), heard, self.pool.submit(
                    register, clip, self.config["high_hz"], heard["words"][-1]["start"])))
            except ValueError:
                continue
        for i, clip, (_, end, pauses), heard, voice in ready:
            natural = pace(clip, words)
            tempo = float(np.clip(phrase["pace"] / natural, self.config["min_tempo"], 1))
            high, ending, clear = voice.result()
            yield dict(audio=clip, seed=seed, take=i, heard=heard, natural_pace=round(natural, 2),
                       tempo=round(tempo, 3), final_pace=natural * tempo, target=phrase["pace"],
                       similarity=round(float(self.voiceprint(clip) @ self.anchor), 4),
                       high_share=round(high, 2), ending=round(ending, 2),
                       clear_share=round(clear, 2), bright=round(brightness(clip), 1),
                       longest_pause_ms=round(1000 * max((b - a for a, b in pauses), default=0)),
                       cut_off=len(clip) / RATE - end < .05 or len(clip) / RATE > limit * .08 - .1)

    def phrase(self, phrase, first_seed):
        found, ranked = [], []
        for seed in range(first_seed, first_seed + self.config["rounds"]):
            found += self.takes(phrase, seed)
            ranked = rank(found, self.config) if found else []
            if found and sum(not take["faults"] for take in ranked) >= 2:
                break
        if not found:
            raise ValueError(f"No usable take of: {phrase['text']}")
        return ranked[0], len(found)

    def perform(self, text, output, first_seed=0):
        """Render a line. If the finished file fails, render it again and keep the best one."""
        text, output = normalise(text), Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        report = None
        for attempt in range(self.config["attempts"]):
            trial = output.with_name(f".{output.stem}.trial.mp3")
            result = self.render(text, trial, first_seed + attempt * self.config["rounds"])
            if report is None or len(result["faults"]) < len(report["faults"]):
                report = result
                trial.replace(output)
            else:
                trial.unlink()
            if report["passed"]:
                break
        output.with_suffix(".json").write_text(json.dumps(report, indent=2, default=float) + "\n")
        return report

    def render(self, text, output, first_seed):
        phrases = plan(text, self.config)
        parts, log = [], []
        lead, tail = .06, .15
        for i, phrase in enumerate(phrases):
            take, tried = self.phrase(phrase, first_seed)
            audio, slower = take.pop("audio"), take["tempo"]
            audio = stretch(audio, slower)
            timed = [dict(w, start=w["start"] / slower, end=w["end"] / slower) for w in take["heard"]["words"]]
            audio, take["gaps_added"] = space(audio, timed, phrase["text"], self.config)
            start, end, _ = speech(audio)
            last = i == len(phrases) - 1
            a, b = int((start - lead) * RATE), int((end + (.35 if last else tail)) * RATE)
            audio = np.pad(audio, (max(0, -a), max(0, b - len(audio))))[max(0, a):max(0, a) + b - a].copy()
            fade = np.linspace(0, 1, RATE // 100)
            audio[:len(fade)] *= fade
            audio[-len(fade):] *= fade[::-1]
            loud = np.abs(audio) > .015
            audio *= .145 / np.sqrt(np.mean(audio[loud] ** 2))
            parts.append(audio)
            if not last:
                parts.append(np.zeros(round((phrase["gap_ms"] / 1000 - lead - tail) * RATE)))
            take["heard"] = take["heard"]["heard"]
            log.append(dict(text=phrase["text"], gap_ms=phrase["gap_ms"], tried=tried, **take))
        audio = np.concatenate(parts)
        audio *= min(1, .86 / np.abs(audio).max())
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1",
                        "-i", "-", "-b:a", "128k", str(output)],
                       input=audio.astype("<f4").tobytes(), check=True)
        return dict(version=VERSION, model=MODEL, first_seed=first_seed, text=text, config=self.config, phrases=log, **self.check(output, text, phrases, log))

    def check(self, path, text, phrases, log):
        """Check the exported file, because joining and encoding can break a good take."""
        audio = read(path)
        heard = self.judge.listen(audio, text)
        faults = [f"phrase {i}: {fault}" for i, p in enumerate(log, 1) for fault in p["faults"]]
        letters = "".join(w["word"] for w in heard["words"])
        excused, extra, at = set(), set(), 0
        for p in log:
            excused |= {at + k for k in p["excused"]["letters"]}
            extra |= set(p["excused"]["extra"])
            at += len("".join(spoken(p["text"])))
        missed = [k for k in np.flatnonzero(faint(heard, self.config)) if k not in excused]
        if missed:
            owner = np.repeat(np.arange(len(heard["words"])), [len(w["word"]) for w in heard["words"]])
            words = sorted({int(owner[k]) for k in missed})
            faults.append("unclear: " + ", ".join(heard["words"][k]["word"] for k in words))
        if set(heard["extra"]) - extra:
            faults.append(f"extra sound, heard: {heard['heard']}")
        pauses, at = speech(audio)[2], 0
        ends = []
        for p in phrases[:-1]:
            at += len(spoken(p["text"]))
            ends.append((heard["words"][at - 1]["end"], heard["words"][at]["start"], p["gap_ms"]))
        measured = []
        for before, after, wanted in ends:
            gap = max((b - a for a, b in pauses if a < after + .1 and b > before - .1), default=0)
            measured.append(round(gap * 1000))
            if abs(gap * 1000 - wanted) > 100:
                faults.append(f"pause is {gap * 1000:.0f} ms, planned {wanted}")
        limit = self.config["max_inner_pause_ms"] / 1000
        stray = [b - a for a, b in pauses if b - a > limit
                 and not any(a < after + .1 and b > before - .1 for before, after, _ in ends)]
        if stray:
            faults.append(f"long silence, {max(stray):.1f} s")
        high, ending, clear = register(audio, self.config["high_hz"], heard["words"][-1]["start"])
        if high > self.config["max_high_share"]:
            faults.append(f"high voice {high:.0%} of the time")
        bright = brightness(audio)
        if smooth(clear, bright, self.config):
            faults.append(f"smooth voice, clear pitch {clear:.0%} of the time, {bright:.0f} dB of treble")
        if ending > 1:
            faults.append("rising ending")
        speed = pace(audio, spoken(text))
        slowest, fastest = self.config["pace_range"]
        if not slowest <= speed <= fastest:
            faults.append(f"pace {speed:.1f}")
        return dict(passed=not faults, faults=faults, pace=round(speed, 2), high_share=round(high, 2),
                    clear_share=round(clear, 2), bright=round(bright, 1), pauses_ms=measured,
                    heard=heard["heard"], clarity=heard["clarity"],
                    excused="".join(letters[k] for k in sorted(excused)))


def folder(line):
    """Give each line its own folder in examples/, so versions of it sit side by side."""
    name = "-".join(re.findall(r"[a-z0-9]+", line.lower().replace("'", ""))[:6]) or "line"
    for n in itertools.count(1):
        path = ROOT / "examples" / (name if n == 1 else f"{name}-{n}")
        if not (path / "line.txt").exists() or normalise((path / "line.txt").read_text()) == normalise(line):
            return path


def next_take(path):
    """Return a free file name, and how many takes this version already has there."""
    for n in itertools.count(1):
        file = path / (f"v{VERSION}.mp3" if n == 1 else f"v{VERSION}-{n}.mp3")
        if not file.exists():
            return file, n - 1


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("lines", nargs="*", help="lines of dialogue. Use | to force a pause.")
    parser.add_argument("--movie", nargs="+", default=[], metavar="NN", help="render film lines by number, such as 05, or all")
    parser.add_argument("--temp", action="store_true", help="write to temp/, for lines you don't want to keep")
    parser.add_argument("--version", action="version", version=f"pipeline version {VERSION}")
    args = parser.parse_args()
    films = sorted(p.parent for p in (ROOT / "movie").glob("*/line.txt"))
    if args.movie != ["all"]:
        unknown = set(args.movie) - {p.name for p in films}
        if unknown:
            parser.error("no such film line: " + ", ".join(sorted(unknown)))
        films = [p for p in films if p.name in args.movie]
    if not args.lines and not films:
        parser.error("give a line, or --movie with a number")
    jobs = []
    for line in dict.fromkeys(" ".join(line.split()) for line in args.lines):
        try:
            normalise(line)
        except ValueError as error:
            parser.error(f"{line}: {error}")
        jobs.append((line, folder(line)))
    jobs += [((p / "line.txt").read_text().strip(), p) for p in films]

    performer, failed = Performer(), 0
    for line, path in jobs:
        if args.temp:
            path = ROOT / "temp" / path.name
        path.mkdir(parents=True, exist_ok=True)
        (path / "line.txt").write_text(line + "\n")
        output, earlier = next_take(path)
        # The same seeds give the same recording, so another take of a line starts from new ones.
        config = performer.config
        report = performer.perform(line, output, earlier * config["attempts"] * config["rounds"])
        failed += not report["passed"]
        print(f"{'ok  ' if report['passed'] else 'FAIL'} {output.relative_to(ROOT)}  {'; '.join(report['faults'])}", flush=True)
    performer.pool.shutdown()
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
