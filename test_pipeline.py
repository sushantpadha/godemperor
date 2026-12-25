import json
import tempfile
import unittest
from unittest import mock
from pathlib import Path

import numpy as np

import judge
import pipeline

ROOT = Path(__file__).resolve().parent
RECORDINGS = ROOT / "tests/recordings"
CONFIG = json.loads((ROOT / "voice.json").read_text())
DINNER = "You had one responsibility. The rice."
A1 = RECORDINGS / "approved.wav"
OLD_DINNER = RECORDINGS / "no-pause.mp3"


def take(clarity, **changes):
    words = [dict(word=w, letters=[0] * (len(w) - 1) + [c])
             for w, c in zip(("KNEEL", "BEFORE", "LATVERIA"), clarity)]
    return dict(dict(heard=dict(words=words, error=0, extra=[]), similarity=.985,
                     cut_off=False, longest_pause_ms=0, high_share=0, clear_share=0, bright=-15, ending=0, pace=3, target=3), **changes)


class Planning(unittest.TestCase):
    def test_line_stays_whole(self):
        self.assertEqual([p["text"] for p in pipeline.plan("I saw it. All of it. Who won?", CONFIG)],
                         ["I saw it. All of it. Who won?"])
        self.assertEqual([p["text"] for p in pipeline.plan("You may leave | through the window.", CONFIG)],
                         ["You may leave", "through the window."])

    def test_sentence_ends(self):
        for text, ends in (("I saw it. \"All of it.\" Who won?", [2, 5]), ("Doom will remember... this.", []),
                           ("Before this day is done, we shall wait.", []), ("One-two! Three.", [1])):
            self.assertEqual(pipeline.sentence_ends(text), ends, text)

    def test_only_short_pauses_grow(self):
        rate, tone = judge.RATE, np.sin(np.arange(judge.RATE) * .1)
        words = [dict(end=1.0, start=0), dict(start=1.2, end=2.2)]
        audio = np.concatenate([tone, np.zeros(rate // 5), tone])
        longer, count = pipeline.lengthen(audio, words, "Kneel. Now.", CONFIG)
        gap = np.diff(judge.speech(longer)[2][0])[0]
        self.assertEqual(count, 1)
        self.assertAlmostEqual(gap, CONFIG["sentence_gap_ms"] / 1000, delta=.05)
        same, count = pipeline.lengthen(audio, words, "Kneel, now.", CONFIG)
        self.assertEqual((count, len(same)), (0, len(audio)))

    def test_words_survive(self):
        for text in ("\"Enough!\" he said. \"Sit.\"", "One - two; three: four", "Wait... what?"):
            joined = " ".join(p["text"] for p in pipeline.plan(text, CONFIG))
            self.assertEqual(judge.spoken(joined), judge.spoken(text))

    def test_normalise(self):
        self.assertEqual(pipeline.normalise("Dr. Banner owes me 1,250 favors."),
                         "Doctor Banner owes me one thousand two hundred fifty favors.")
        for bad in ("Meet at 7:30.", "...", "Pay 3.5 now."):
            with self.assertRaises(ValueError):
                pipeline.normalise(bad)

    def test_syllables(self):
        for word, count in dict(responsibility=6, humiliation=5, generous=3, reviewed=2, rice=1,
                                games=1, apparently=4, people=2, agreed=2, consequences=4).items():
            self.assertEqual(judge.syllables(word), count, word)


class Ranking(unittest.TestCase):
    def test_faults(self):
        best = pipeline.rank([take([0, -9, 0]), take([0, 0, 0]), take([0, 0, 0], similarity=.9)], CONFIG)
        self.assertEqual([t["faults"] for t in best][0], [])
        self.assertEqual(sum(bool(t["faults"]) for t in best), 2)

    def test_stall(self):
        best = pipeline.rank([take([0, 0, 0], longest_pause_ms=3280)], CONFIG)[0]
        self.assertEqual(best["faults"], ["long silence"])

    def test_blind_spot(self):
        best = pipeline.rank([take([0, 0, -9]) for _ in range(4)], CONFIG)[0]
        self.assertEqual((best["faults"], best["excused"]["letters"]), ([], [18]))


class Repair(unittest.TestCase):
    def test_retries_and_keeps_the_better_file(self):
        performer = pipeline.Performer.__new__(pipeline.Performer)
        performer.config = CONFIG
        for outcomes, kept in (([["a"], []], b"3"), ([["a"], ["b", "c"], ["d", "e"], ["f", "g"]], b"0"), ([[]], b"0")):
            runs = iter(outcomes)

            def render(text, path, seed):
                path.write_bytes(str(seed).encode())
                faults = next(runs)
                return dict(faults=faults, passed=not faults)

            performer.render = render
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "new" / "line.mp3"
                report = performer.perform("Kneel before me.", path)
                self.assertEqual(path.read_bytes(), kept)
                self.assertEqual(json.loads(path.with_suffix(".json").read_text()), report)
                self.assertEqual(len(list(path.parent.iterdir())), 2)


class Naming(unittest.TestCase):
    def test_takes_are_never_overwritten(self):
        with tempfile.TemporaryDirectory() as root, mock.patch.object(pipeline, "ROOT", Path(root)):
            first = pipeline.folder("Kneel before me.")
            first.mkdir(parents=True)
            (first / "line.txt").write_text("Kneel before me.\n")
            self.assertEqual(pipeline.folder("Kneel before me."), first)
            self.assertNotEqual(pipeline.folder("Kneel before me!"), first)
            file, earlier = pipeline.next_take(first)
            file.touch()
            again, later = pipeline.next_take(first)
            self.assertNotEqual(file, again)
            self.assertEqual((earlier, later), (0, 1))


class Alignment(unittest.TestCase):
    def test_repeated_letters(self):
        path = [0, 1, 0, 1, 1, 2]
        logp = np.log(np.full((6, 3), .05) + .85 * np.eye(3)[path])
        self.assertEqual(judge.align(logp, [1, 1, 2]), [[1], [3, 4], [5]])


@unittest.skipUnless(A1.exists() and OLD_DINNER.exists(), "needs the local recordings")
class KnownRecordings(unittest.TestCase):
    """The judge has to pass the approved take and fail recordings we know are broken."""

    @classmethod
    def setUpClass(cls):
        cls.performer = pipeline.Performer.__new__(pipeline.Performer)
        cls.performer.config, cls.performer.judge = CONFIG, judge.Judge()

    def faults(self, audio, text):
        import soundfile as sf
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "clip.wav"
            sf.write(path, audio, judge.RATE)
            return self.performer.check(path, text, pipeline.plan(text, CONFIG), [])["faults"]

    def test_approved(self):
        self.assertEqual(self.faults(judge.read(A1), "Consider your error. Then return."), [])

    def test_missing_pause(self):
        self.assertTrue(any("pause" in f for f in self.faults(judge.read(OLD_DINNER), DINNER)))

    def test_faults_a_listener_reported(self):
        for name, text, fault in (
                ("to-go", "You said one last game three games ago.", "unclear: AGO"),
                ("rising-rice", DINNER, "rising ending"),
                ("high-voice", "Every empire begins with a man who refuses to apologize for the furniture.",
                 "high voice"),
                ("smooth-voice", "Every empire begins with a man who refuses to apologize for the furniture.",
                 "smooth voice"),
                ("garbage-ending", "Enjoy this moment. I shall deny it ever happened.", "long silence")):
            faults = self.faults(judge.read(RECORDINGS / f"{name}.mp3"), text)
            self.assertTrue(any(fault in f for f in faults), (name, faults))

    def test_film_is_never_smooth(self):
        for path in sorted((ROOT / "movie").glob("*/film.wav")):
            audio = judge.read(path)
            clear = judge.register(audio, CONFIG["high_hz"], 0)[2]
            self.assertFalse(pipeline.smooth(clear, judge.brightness(audio), CONFIG), path.parent.name)

    def test_damaged(self):
        audio, text = judge.read(A1), "Consider your error. Then return."
        rate = judge.RATE
        self.assertTrue(self.faults(audio[:int(3.6 * rate)], text), "last word cut")
        self.assertTrue(self.faults(np.interp(np.arange(0, len(audio), 1.6), np.arange(len(audio)), audio), text), "too fast")
        for wrong in ("terror", "errors", "era"):
            self.assertTrue(self.faults(audio, f"Consider your {wrong}. Then return."), wrong)
        dinner = judge.read(OLD_DINNER)
        for wrong in ("price", "ice"):
            self.assertTrue(any("unclear" in f or "extra" in f for f in
                                self.faults(dinner, f"You had one responsibility. The {wrong}.")), wrong)


if __name__ == "__main__":
    unittest.main()
