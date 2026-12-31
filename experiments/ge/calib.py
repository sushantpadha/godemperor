"""Run the acoustic screen on film clips and takes the listener has judged."""
from common import ROOT
from score import acoustics
files = [ROOT/f"movie/{i:02d}/film.wav" for i in range(1,13)]
files += [ROOT/"examples/latveria-does-not-negotiate-you-have/v4.1.mp3", ROOT/"examples/doom-will-remember-this/v4.1.mp3",
          ROOT/"examples/bring-me-the-red-controller/v4.1.mp3", ROOT/"examples/every-empire-begins-with-a-man/v4.1.mp3",
          ROOT/"examples/every-empire-begins-with-a-man/v3.mp3", ROOT/"private/runs/Film 2/05/S1 measured.wav",
          ROOT/"private/runs/Film 2/03/R1 command.wav"]
if __name__ == "__main__":
    for f in files:
        if f.exists():
            m = acoustics(f)
            print(f.parent.name[:25], f.name[:20], "high", m["high_share"], "clear", m["clear_share"], "bright", m["bright"])
