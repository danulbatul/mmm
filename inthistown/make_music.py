"""
Makes royalty-free background music from scratch (pure math, no samples, 100% yours to use).
Slow sad piano arpeggios + soft pad + hall reverb.

Usage:
  python make_music.py                      # default: A minor, 68 bpm, 100 s
  python make_music.py --key D --bpm 60 --seed 3 --prog "i VI III VII"
Output: ./music/<name>.wav  (make_voice.py picks tracks from ./music automatically)

Real tracks sound better: drop royalty-free .mp3/.wav files into ./music too
(YouTube Audio Library, Pixabay Music). Delete this placeholder when you have them.
"""
import argparse, wave
from pathlib import Path
import numpy as np

SR = 44100
MUSIC = Path(__file__).parent / "music"
KEYS = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
# chord degrees in a minor key -> (semitones from tonic, quality)
DEGREES = {"i": (0, "m"), "iv": (5, "m"), "v": (7, "m"), "V": (7, "M"), "VI": (8, "M"),
           "III": (3, "M"), "VII": (10, "M"), "ii0": (2, "d")}


def chord_notes(tonic_midi, degree):
    root_off, q = DEGREES[degree]
    root = 50 + (tonic_midi + root_off - 50) % 12          # keep every chord root in D3..C#4
    third = 3 if q in "md" else 4
    fifth = 6 if q == "d" else 7
    arp = [root, root + fifth, root + 12, root + 12 + third]  # 1-5-8-10 open voicing
    return root - 12, arp


def piano(freq, dur, vel, rng):
    t = np.arange(int(dur * SR)) / SR
    s = np.zeros_like(t)
    for h in range(1, 10):
        fh = h * freq * np.sqrt(1 + 0.0004 * h * h)      # slight piano-string inharmonicity
        if fh > 14000:
            break
        s += (1 / h ** 1.5) * np.sin(2 * np.pi * fh * t + rng.uniform(0, 6.3)) * np.exp(-t * (0.9 + 0.8 * h))
    s *= np.minimum(1, t / 0.005) * np.minimum(1, (dur - t) / 0.15)
    return vel * s


def pad(freqs, dur):
    t = np.arange(int(dur * SR)) / SR
    s = sum(np.sin(2 * np.pi * f * d * t) for f in freqs for d in (0.997, 1.003))
    env = np.minimum(1, t / 1.2) * np.minimum(1, (dur - t) / 1.2)
    return s * env / (2 * len(freqs))


def reverb(x, seconds=2.8, seed=0):
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ir = rng.standard_normal(n) * np.exp(-t * 2.4)
    ir = np.convolve(ir, np.ones(8) / 8, mode="same")       # darker tail
    ir[: int(0.02 * SR)] = 0                                 # 20 ms pre-delay
    N = 1 << int(np.ceil(np.log2(len(x) + n)))
    y = np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)[: len(x)]
    return y / (np.abs(y).max() + 1e-9)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", default="A")
    ap.add_argument("--bpm", type=float, default=68)
    ap.add_argument("--seconds", type=float, default=100)
    ap.add_argument("--prog", default="i VI III VII")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--name", default="")
    a = ap.parse_args()

    rng = np.random.default_rng(a.seed)
    tonic = 48 + KEYS[a.key.upper()]
    beat = 60 / a.bpm
    bar = 4 * beat
    prog = a.prog.split()
    total = int((a.seconds + 4) * SR)
    dry = np.zeros(total)
    pads = np.zeros(total)
    pattern = [0, 1, 2, 3, 2, 1, 2, 1]
    midi = lambda n: 440 * 2 ** ((n - 69) / 12)

    nbars = int(a.seconds / bar)
    for b in range(nbars):
        bass, arp = chord_notes(tonic, prog[b % len(prog)])
        t0 = b * bar
        swell = 0.75 + 0.25 * np.sin(2 * np.pi * b / 16)    # slow dynamic arc
        intro = min(1, (b + 1) / 3)                          # gentle first bars
        notes = [(bass, t0, bar + 1.5, 0.55)]
        for i, k in enumerate(pattern):
            if b < 2 and i % 2:                              # sparse intro
                continue
            notes.append((arp[k], t0 + i * beat / 2 + rng.normal(0, 0.008), 2.4, rng.uniform(0.22, 0.32)))
        for n, st, dur, vel in notes:
            s = piano(midi(n), dur, vel * swell * intro, rng)
            i0 = max(0, int(st * SR))
            dry[i0:i0 + len(s)] += s[: total - i0]
        p = pad([midi(n) for n in arp[:3]], bar + 1.2)
        i0 = int(t0 * SR)
        pads[i0:i0 + len(p)] += p[: total - i0] * 0.05 * swell

    mix = dry + pads
    left = 0.75 * mix + 0.35 * reverb(mix, seed=a.seed) * np.abs(mix).max()
    right = 0.75 * mix + 0.35 * reverb(mix, seed=a.seed + 1) * np.abs(mix).max()
    st = np.stack([left, right], 1)[: int(a.seconds * SR)]
    fade = int(3 * SR)
    st[-fade:] *= np.linspace(1, 0, fade)[:, None]
    st = st / np.abs(st).max() * 0.6

    MUSIC.mkdir(exist_ok=True)
    name = a.name or f"placeholder-sad-piano-{a.key}-{int(a.bpm)}"
    out = MUSIC / f"{name}.wav"
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())
    print(f"wrote {out} ({a.seconds:.0f}s, {a.key} minor, {a.bpm:.0f} bpm, {' '.join(prog)})")


if __name__ == "__main__":
    main()
