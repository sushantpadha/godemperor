"""Build docs/report.html. Run docs/report-builder/collect.py first, then this, from the project root."""
import base64
import html
import json
import subprocess
from pathlib import Path

D = json.loads(Path("docs/report-builder/data.json").read_text())
FILM = json.loads(Path("docs/report-builder/film.json").read_text())
PURPLE, BLUE, ORANGE, GRAY = "#483e8c", "#1b76d2", "#dc8969", "#767676"
TINT = {PURPLE: "#e6e3f3", BLUE: "#ddebf9", ORANGE: "#f9e6de", None: "#fff"}


def text(x, y, s, size=14, anchor="middle", fill="#000", extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{fill}" {extra}>{html.escape(str(s))}</text>'


def box(x, y, w, h, lines, tint=None):
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{TINT[tint]}" stroke="#000"/>'
    top = y + h / 2 - (len(lines) - 1) * 9 + 5
    return out + "".join(text(x + w / 2, top + i * 18, s, 15 if i == 0 else 13, fill="#000" if i == 0 else "#444")
                         for i, s in enumerate(lines))


def arrow(points, dashed=False):
    path = "M" + " L".join(f"{x} {y}" for x, y in points)
    return f'<path d="{path}" fill="none" stroke="#000" marker-end="url(#tip)"{" stroke-dasharray=\'5 4\'" if dashed else ""}/>'


def figure(number, w, h, body, caption, label):
    return (f'<figure id="fig{number}"><div class="wide"><svg viewBox="0 0 {w} {h}" style="min-width:{min(w, 1000)}px" '
            f'role="img" aria-label="{html.escape(label)}"><defs><marker id="tip" viewBox="0 0 10 10" refX="9" refY="5" '
            f'markerWidth="8" markerHeight="8" orient="auto"><path d="M0 1L9 5L0 9z"/></marker></defs>{body}</svg></div>'
            f'<figcaption><b>Figure {number}.</b> {caption}</figcaption></figure>')


def pipeline():
    w, gap, y, h = 120, 60, 130, 84
    x = [i * (w + gap) + 10 for i in range(7)]
    mid = y + h / 2
    names = [(["Your line"], None), (["Prepare", "write numbers", "as words"], None), (["Voice", "Qwen3-TTS", "0.6B Base"], PURPLE),
             (["Judge takes", "letters, pitch", "and speaker"], BLUE), (["Pauses", "lengthen short", "sentence gaps"], None),
             (["Judge MP3", "letters, pitch", "and timing"], BLUE), (["Finished", "MP3 and", "JSON report"], None)]
    s = "".join(box(x[i], y, w, h, *n) for i, n in enumerate(names))
    for i, label in enumerate(["text", "whole line", "6 takes", "best take", "MP3", "pass"]):
        s += arrow([(x[i] + w, mid), (x[i + 1], mid)]) + text(x[i] + w + gap / 2, mid - 9, label, 12)
    s += box(x[2] - 25, 10, w + 50, 56, ["Film clips 07 and 04", "one after the other"], ORANGE)
    s += arrow([(x[2] + w / 2, 66), (x[2] + w / 2, y)]) + text(x[2] + w / 2 + 8, 102, "voice to copy", 12, "start")
    s += box(x[3] + 5, 10, w + 50, 56, ["Film clips 01 to 09", "averaged voiceprint"], ORANGE)
    s += arrow([(x[3] + w / 2 + 20, 66), (x[3] + w / 2 + 20, y)]) + text(x[3] + w / 2 + 28, 102, "speaker to match", 12, "start")
    b = y + h
    s += arrow([(x[3] + w / 2, b), (x[3] + w / 2, b + 38), (x[2] + w / 2 + 20, b + 38), (x[2] + w / 2 + 20, b)], True)
    s += text(x[3] + w / 2 + 10, b + 42, "fewer than 2 pass: 6 more takes, 18 at most", 13, "start")
    s += arrow([(x[5] + w / 2, b), (x[5] + w / 2, b + 78), (x[2] + w / 2 - 20, b + 78), (x[2] + w / 2 - 20, b)], True)
    s += text(x[3] + w + 60, b + 96, "MP3 fails: render the line again, 3 more times at most", 13)
    return figure(1, 1220, 325, s, "One line on its way through <code>pipeline.py</code>. Purple is the voice model, blue is the judge, "
                  "orange is recorded audio and white is ordinary code. The dashed arrows are the two retry loops.",
                  "Pipeline from a line of text through voice model, judge, pauses and a second check, with two retry loops")


def voice():
    s = box(10, 20, 170, 56, ["Reference audio", "clips 07 and 04"], ORANGE) + box(10, 160, 170, 56, ["Reference words", "their transcripts"], ORANGE)
    s += box(10, 250, 170, 56, ["New line", '"For I am Doom."'])
    s += box(290, 10, 170, 50, ["Speaker encoder"], PURPLE) + box(290, 84, 170, 50, ["Speech encoder"], PURPLE)
    s += box(620, 90, 180, 110, ["Talker", "28-layer language", "model over sound"], PURPLE) + box(940, 115, 150, 60, ["Speech decoder"], PURPLE)
    s += arrow([(180, 40), (290, 40)]) + arrow([(180, 58), (235, 58), (235, 109), (290, 109)])
    s += text(235, 31, "sound", 12)
    s += arrow([(460, 35), (710, 35), (710, 90)]) + text(580, 27, "who: 1,024 numbers", 13)
    s += arrow([(460, 109), (620, 109)]) + text(540, 101, "how: sound codes", 13)
    s += arrow([(180, 188), (560, 188), (560, 145), (620, 145)]) + text(370, 180, "what the clips say", 13)
    s += arrow([(180, 278), (590, 278), (590, 180), (620, 180)]) + text(385, 270, "what to say next", 13)
    s += arrow([(800, 145), (940, 145)]) + text(870, 122, "16 codes", 13) + text(870, 137, "every 80 ms", 13)
    s += arrow([(1090, 145), (1190, 145)]) + text(1140, 137, "one take", 13)
    return figure(2, 1200, 320, s, "Inside the voice model. The talker reads the clips' words and sound codes, then carries on with the new line "
                  "as if the same speech never stopped. So it copies the pitch and pace of whatever it heard last.",
                  "Qwen3-TTS data flow from reference audio, transcript and new phrase to one take")


def contest():
    c = json.loads(Path("docs/report-builder/contest.json").read_text())
    left, wide, limit = 90, 380, 45
    s = text(left, 24, "Time with a clear, smooth pitch", 13, "start") + text(560, 24, "Last word", 13, "start") + text(680, 24, "Pace", 13, "start") + text(750, 24, "Result", 13, "start")
    s += f'<line x1="{left + wide * limit / 100}" x2="{left + wide * limit / 100}" y1="38" y2="296" stroke="#000" stroke-dasharray="4 4"/>' + text(left + wide * limit / 100, 314, "limit 45%", 13)
    for i, t in enumerate(c["takes"]):
        y, bad = 60 + i * 42, bool(t["faults"])
        color, share = ORANGE if bad else BLUE if t["chosen"] else GRAY, t["clear_share"] * 100
        s += f'<g><title>Take {i + 1}: score {t["cost"]:.2f}, speaker match {t["similarity"]:.3f}</title><rect x="0" y="{y - 20}" width="1180" height="40" fill="transparent"/>'
        s += text(10, y + 5, f"Take {i + 1}", 14, "start") + f'<rect x="{left}" y="{y - 11}" width="{max(share / 100 * wide, 1):.0f}" height="22" fill="{color}"/>' + text(left + share / 100 * wide + 8, y + 5, f"{share:.0f}%", 14, "start")
        s += text(560, y + 5, "goes up" if t["ending"] > 1 else "stays low", 14, "start") + text(680, y + 5, f'{t["pace"]:.1f}', 14, "start")
        result = "Rejected: " + ", ".join(t["faults"]) if bad else f'{"Passed"}, score {t["cost"]:.2f}'
        s += text(750, y + 5, result, 14, "start", extra='font-weight="700"' if t["chosen"] else "") + "</g>"
    return figure(3, 1180, 322, s, f'Six real takes of "{html.escape(c["text"])}" The model said the right words every time, but it did not always stay in character. '
                  "The lowest score wins, and faults add the most to it.", "Six takes of one phrase with time in a smooth voice, ending, pace and result")

def letters():
    s, size = "", 58
    for k, (word, x0) in enumerate((("error", 70), ("terror", 640))):
        row = D["letters"][word]
        heard = [""] * (len(word) - 5) + list("ERROR")
        s += text(x0, 24, f'Checking for "{word}"', 16, "start", extra='font-weight="700"')
        for j, (want, got, m) in enumerate(zip(word.upper(), heard, row["letters"])):
            x, bad = x0 + j * (size + 10), m < -3
            s += f'<rect x="{x}" y="46" width="{size}" height="46" fill="#fff" stroke="#000" {"stroke-dasharray=\'4 4\'" if not got else ""}/>' + text(x + size / 2, 76, got or "none", 20 if got else 13)
            s += f'<rect x="{x}" y="128" width="{size}" height="46" fill="{TINT[ORANGE if bad else BLUE]}" stroke="#000"/>' + text(x + size / 2, 158, want, 20)
            s += f'<line x1="{x + size / 2}" x2="{x + size / 2}" y1="92" y2="128" stroke="#000" {"stroke-dasharray=\'4 4\'" if bad else ""}/>'
            s += text(x + size / 2, 196, f"{m:.1f}".replace("-0.0", "0.0"), 14, extra='font-weight="700"' if bad else "")
        s += text(x0, 226, "Fails, because one letter is below -3" if min(row["letters"]) < -3 else "Passes, because every letter matched", 14, "start")
    s += text(60, 74, "heard", 13, "end") + text(60, 156, "wanted", 13, "end") + text(60, 196, "score", 13, "end")
    return figure(4, 1120, 240, s, "The same recording of \"error\", checked against the right word and a wrong one. A score of 0 means the wanted letter was the best match for the sound. "
                  "Averaging the six scores gives -2.2, which looks harmless, so we fail a word on its worst letter.",
                  "Letter scores for error, all zero, and terror, where the first T scores minus 12.9")


def film_waves():
    s, longest = "", max(r[k]["shown"] for r in FILM for k in ("film", "ours"))
    scale, row = 800 / longest, 74
    for i, r in enumerate(FILM):
        top = 34 + i * row
        s += text(10, top + 24, r["id"], 15, "start", extra='font-weight="700"')
        for side, color, mid in (("film", ORANGE, top + 14), ("ours", BLUE, top + 46)):
            w = r[side]
            step, high = w["shown"] * scale / len(w["peaks"]), max(w["peaks"])
            pts = [(70 + j * step, p / high * 14) for j, p in enumerate(w["peaks"])]
            s += (f'<path fill="{color}" d="M' + " L".join(f"{x:.1f} {mid - p:.1f}" for x, p in pts) + " L"
                  + " L".join(f"{x:.1f} {mid + p:.1f}" for x, p in reversed(pts)) + f'Z"><title>{r["id"]}: {html.escape(r["text"])}</title></path>')
            quiet = sum(w["pauses"]) / 1000
            s += text(895, mid + 5, f'{w["pace"]:.1f}', 14) + text(1000, mid + 5, f"{quiet:.1f} s" if quiet > .05 else "none", 14)
    s += text(895, 18, "Pace", 13) + text(1000, 18, "Silence inside", 13)
    s += f'<rect x="70" y="6" width="14" height="14" fill="{ORANGE}"/>' + text(90, 18, "film", 13, "start") + f'<rect x="140" y="6" width="14" height="14" fill="{BLUE}"/>' + text(160, 18, "ours", 13, "start")
    end = 34 + len(FILM) * row
    for t in range(0, int(longest) + 1, 2):
        s += f'<line x1="{70 + t * scale:.1f}" x2="{70 + t * scale:.1f}" y1="{end}" y2="{end + 6}" stroke="#000"/>' + text(70 + t * scale, end + 22, f"{t} s", 12)
    s += f'<line x1="70" x2="{70 + int(longest) * scale:.1f}" y1="{end}" y2="{end}" stroke="#000"/>'
    return figure(6, 1070, end + 30, s, "All 12 film lines on one time scale, with our version under each original. Most gaps in the orange shapes are pauses inside a sentence. The one in line 01 falls between two.",
                  "Waveforms of twelve film lines and our versions, with pace and total pause time")


def references():
    rows = [("07, then 04", 9, 10), ("07, then 05", 10, 9), ("04", 10, 8), ("01, then 07", 5, 4), ("05, then 07", 8, None),
            ("02", 5, None), ("03", 5, None), ("05", 4, None), ("07, then 02", 3, None), ("07, then 03", 1, None)]
    s = text(130, 20, "Short new lines", 13, "start", extra='font-weight="700"') + text(610, 20, "Lines that broke before", 13, "start", extra='font-weight="700"')
    for i, (name, *scores) in enumerate(rows):
        y = 34 + i * 34
        s += text(10, y + 16, name, 14, "start", extra='font-weight="700"' if not i else "")
        for x, good, total in ((130, scores[0], 18), (610, scores[1], 24)):
            if good is None:
                s += text(x, y + 16, "not tested", 13, "start", GRAY)
                continue
            s += f'<rect x="{x}" y="{y}" width="{300 * good / total:.0f}" height="22" fill="{"#c4c4c4" if i else BLUE}"/>' + text(x + 300 * good / total + 8, y + 16, f"{good} of {total}", 14, "start")
    return figure(5, 1000, 34 + len(rows) * 34, s, "Takes with no fault, by reference clip. Blue is the one we use. The right side has four lines that broke in earlier versions.",
                  "Takes that pass by reference clip, on short lines and on lines that broke before")


def line_one():
    r = FILM[0]; scale = 1010 / max(r[k]["shown"] for k in ("film", "ours")); X = lambda t: 60 + t * scale; s = ""
    H = lambda base, hz: base - (min(max(hz, 60), 140) - 60) * .75
    for side, color, top in (("film", ORANGE, 30), ("ours", BLUE, 260)):
        w, mid, base = r[side], top + 40, top + 175
        s += text(10, top + 45, "Film" if side == "film" else "4.1", 15, "start", extra='font-weight="700"')
        step, high = w["shown"] * scale / len(w["peaks"]), max(w["peaks"])
        pts = [(60 + j * step, p / high * 32) for j, p in enumerate(w["peaks"])]
        s += (f'<path fill="{color}" d="M' + " L".join(f"{x:.1f} {mid - p:.1f}" for x, p in pts) + " L" + " L".join(f"{x:.1f} {mid + p:.1f}" for x, p in reversed(pts)) + 'Z"/>')
        for k, (word, a, b) in enumerate(w["words"]):
            s += f'<line x1="{X(a):.1f}" x2="{X(b):.1f}" y1="{top + 78}" y2="{top + 78}" stroke="#000" stroke-width="2"/>' + text(X((a + b) / 2), top + (94 if k % 2 == 0 else 108), word.lower(), 12)
        a, b = w["words"][1][2], w["words"][2][1]
        s += text(X((a + b) / 2), mid + 5, f"{max(w['pauses']) / 1000:.2f} s pause", 14)
        for hz in (80, 120):
            s += f'<line x1="60" x2="1070" y1="{H(base, hz)}" y2="{H(base, hz)}" stroke="#ccc" stroke-dasharray="3 4"/>' + text(54, H(base, hz) + 4, f"{hz} Hz", 11, "end")
        s += "".join(f'<circle cx="{X(t):.1f}" cy="{H(base, hz):.1f}" r="2.5" fill="{color}"/>' for t, hz in w["pitch"] if hz < 140)
    s += "".join(f'<line x1="{X(t):.1f}" x2="{X(t):.1f}" y1="450" y2="456" stroke="#000"/>' + text(X(t), 472, f"{t} s", 12) for t in range(0, int(1010 / scale) + 1)) + f'<line x1="60" x2="1070" y1="450" y2="450" stroke="#000"/>'
    return figure(7, 1090, 482, s, "Film line 01 and ours on one time scale. Dots are pitch, and they only appear where the voice has a clear one. Growl has none, so the film shows few. Ours keeps a clear pitch through the last phrase and jumps up on \"deter\".",
                  "Waveform, words and pitch for film line 01 against version 4.1")


def direction():
    s = text(10, 24, "Direction", 13, "start") + text(270, 24, "Pace, syllables per second", 13, "start") + text(690, 24, "Loudness, dB", 13, "start")
    rows = json.loads(Path("docs/report-builder/data/directions.json").read_text())
    mean = lambda way, key: sum(r[key] for r in rows if r["way"] == way) / sum(r["way"] == way for r in rows)
    for i, (way, name) in enumerate((("none", "No direction"), ("fast", "Very fast, in a rush"), ("slow", "Extremely slowly"), ("soft", "Whisper very softly"), ("angry", "Shout with fury"), ("doom", "Low, dark, full of contempt"))):
        y, color = 38 + i * 34, BLUE if i else GRAY
        s += text(10, y + 16, name, 14, "start") + f'<rect x="270" y="{y}" width="{mean(way, "pace") * 80:.0f}" height="22" fill="{color}"/>' + text(278 + mean(way, "pace") * 80, y + 16, f"{mean(way, 'pace'):.2f}", 14, "start")
        s += f'<rect x="690" y="{y}" width="{(mean(way, "rms") + 30) * 12:.0f}" height="22" fill="{color}"/>' + text(698 + (mean(way, "rms") + 30) * 12, y + 16, f"{mean(way, 'rms'):.1f}", 14, "start")
    return figure(8, 1000, 246, s, "What our model did with five directions, averaged over 12 takes each. If it listened, the fast bar would be long and the whisper bar short. Loudness bars start at -30 dB.",
                  "Pace and loudness barely change with a written direction")


def audio(path, label):
    path = Path(path)
    data = path.read_bytes() if path.suffix == ".mp3" else subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-b:a", "96k", "-f", "mp3", "-"], capture_output=True, check=True).stdout
    return f'<audio controls preload="none" aria-label="{html.escape(label)}" src="data:audio/mpeg;base64,{base64.b64encode(data).decode()}"></audio>'


def row(head, note, *cells):
    return f'<tr><th scope="row">{html.escape(head)}<small>{html.escape(note)}</small></th>' + "".join(f'<td data-side="{side}">{audio(path, side + " " + head)}</td>' for side, path in cells) + "</tr>"


line = lambda folder: Path(folder, "line.txt").read_text().strip()
PAIRS = [("movie/01", "Picked version 4"), ("movie/03", "Picked the whole line"), ("examples/latveria-does-not-negotiate-you-have", "Picked the whole line, but it needs gaps between sentences"),
         ("examples/dr-banner-your-calculations-are-wrong", "Picked the whole line"), ("examples/doom-will-remember-this", "Picked the whole line"), ("examples/every-empire-begins-with-a-man", "Picked the whole line")]
blind = "".join(row(line(f), pick, ("Whole line", f"docs/report-builder/data/whole-{n}.mp3"), ("Version 4", f"{f}/v4.mp3")) for n, (f, pick) in enumerate(PAIRS, 1))
# Lines that name people the listener knows stay out of a report that gets passed around.
SHOW = [("every-empire-begins-with-a-man", "The listener's favorite. Darker than the last one."), ("latveria-does-not-negotiate-you-have", "\"Great for the deadpan style we have.\""),
        ("dr-banner-your-calculations-are-wrong", "Not reviewed yet"), ("doom-will-remember-this", "Not reviewed yet"), ("bring-me-the-red-controller", "Not reviewed yet"), ("doom-is-smiling", "Not reviewed yet")]
listen = "".join(row(line(f"examples/{f}"), note, ("Version 4.1", f"examples/{f}/v4.1.mp3")) for f, note in SHOW)
film_listen = "".join(row(r["id"], r["text"], ("Film", f"movie/{r['id']}/film.wav"), ("Version 4.1", f"movie/{r['id']}/v4.1.mp3")) for r in FILM)
total = lambda side: round(sum(sum(r[side]["pauses"]) for r in FILM) / 1000)
low = lambda side: f"{min(r[side]['pace'] for r in FILM):.1f}"
high = lambda side: f"{max(r[side]['pace'] for r in FILM):.1f}"
page = Path("docs/report-builder/template.html").read_text()
for name, value in dict(PIPELINE=pipeline(), VOICE=voice(), CONTEST=contest(), LETTERS=letters(), REFERENCES=references(), BLIND=blind, LISTEN=listen, FILMFIG=film_waves(), LINEONE=line_one(),
                        FILMLISTEN=film_listen, DIRECTION=direction(), FSIL=total("film"), OSIL=total("ours"), FLOW=low("film"), FHIGH=high("film"), OLOW=low("ours"), OHIGH=high("ours"),
                        PASSED=sum(r["passed"] for r in FILM)).items():
    assert page.count(f"[[{name}]]") == 1, name
    page = page.replace(f"[[{name}]]", str(value))
assert "[[" not in page.split("<script>")[0]
Path("docs/report.html").write_text(page)
print("docs/report.html", len(page) // 1024, "KB")
