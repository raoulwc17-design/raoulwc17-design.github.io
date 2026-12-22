#!/usr/bin/env python3
"""Make a simple, original, royalty-free background track for a Reel.

Usage: python3 tools/make_music.py out.wav [seed] [seconds]

Soft pad chords + a plucked arpeggio + a light kick/hat beat, with fade in/out.
The seed picks the key, tempo and chord progression, so tracks vary between runs.
Everything is synthesized here, so there are no copyright issues.
"""
import sys
import wave
import numpy as np

SR = 44100


def note_freq(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def env(n, a=0.01, r=0.3):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / r)
    return e


def main():
    out = sys.argv[1]
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    secs = float(sys.argv[3]) if len(sys.argv) > 3 else 18.0
    rng = np.random.default_rng(seed)
    root = 57 + int(rng.integers(0, 7))          # A3..D#4
    bpm = float(rng.choice([96, 100, 104, 108, 112]))
    progs = [[0, 9, 5, 7], [0, 7, 9, 5], [9, 5, 0, 7], [0, 5, 9, 7], [5, 7, 0, 9]]
    prog = progs[int(rng.integers(0, len(progs)))]
    beat = 60 / bpm
    bar = 4 * beat
    n = int(secs * SR)
    mix = np.zeros(n)
    t_all = np.arange(n) / SR

    def chord(deg):
        minor = deg in (9, 4, 2)
        third = 3 if minor else 4
        return [root + deg - 12, root + deg, root + deg + third, root + deg + 7]

    nbars = int(np.ceil(secs / bar))
    for b in range(nbars):
        notes = chord(prog[b % len(prog)])
        s = int(b * bar * SR)
        e = min(n, int((b + 1) * bar * SR))
        if s >= n:
            break
        tt = np.arange(e - s) / SR
        pad = np.zeros(e - s)
        for m in notes[1:]:
            f = note_freq(m)
            pad += np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt + 0.5)
        pad *= np.minimum(1, tt / 0.4) * np.minimum(1, (tt[-1] - tt + 1e-3) / 0.3)
        mix[s:e] += 0.05 * pad
        # bass
        f = note_freq(notes[0] - 12)
        mix[s:e] += 0.12 * np.sin(2 * np.pi * f * tt) * np.minimum(1, tt / 0.05) * np.exp(-tt / 1.5)
        # arpeggio, 8th notes
        arp = [notes[1], notes[2], notes[3], notes[2] + 12, notes[3], notes[2], notes[1] + 12, notes[3]]
        for i, m in enumerate(arp):
            st = s + int(i * beat / 2 * SR)
            ln = min(int(0.5 * SR), n - st)
            if ln <= 0:
                continue
            tn = np.arange(ln) / SR
            f = note_freq(m + 12)
            tone = np.sin(2 * np.pi * f * tn) + 0.25 * np.sin(2 * np.pi * 3 * f * tn)
            mix[st:st + ln] += 0.06 * tone * env(ln, 0.005, 0.18)
    # drums
    nbeats = int(secs / beat) + 1
    for k in range(nbeats):
        st = int(k * beat * SR)
        if st >= n:
            break
        if k >= 4:  # beat comes in after the first bar
            ln = min(int(0.25 * SR), n - st)
            tn = np.arange(ln) / SR
            kick = np.sin(2 * np.pi * (50 + 90 * np.exp(-tn / 0.03)) * tn) * np.exp(-tn / 0.12)
            mix[st:st + ln] += (0.35 if k % 2 == 0 else 0.2) * kick
        hs = st + int(beat / 2 * SR)
        ln = min(int(0.05 * SR), n - hs)
        if ln > 0 and k >= 2:
            hat = rng.standard_normal(ln) * np.exp(-np.arange(ln) / SR / 0.012)
            mix[hs:hs + ln] += 0.04 * hat
    # fades + normalize
    fade = np.minimum(1, t_all / 1.0) * np.minimum(1, (secs - t_all) / 1.5)
    mix *= np.clip(fade, 0, 1)
    mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.8
    stereo = np.stack([mix, np.roll(mix, 200) * 0.95], axis=1)
    data = (stereo * 32767).astype("<i2")
    with wave.open(out, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print(out, f"bpm={bpm} root={root} prog={prog}")


if __name__ == "__main__":
    main()
