"""Faults from stored measurements. Limits are calibrated in calib.py on film clips and
takes the listener judged: clear pitch above 45% marked both known breakdowns, while the
older treble and high-pitch limits also rejected film clips, so they are looser here."""


def faults(r):
    found = []
    if r["wer"] > 0:
        found.append("words")
    if r["similarity"] < 0.955:
        found.append("speaker")
    if r["clear_share"] > 0.45 or r["bright"] < -23:
        found.append("smooth")
    if r["high_share"] > 0.55:
        found.append("high")
    if r["sec_per_syllable"] > 0.6 or r["longest_pause"] > 1.3:
        found.append("stall")
    return found
