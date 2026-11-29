"""
Generates two PLACEHOLDER music files (stdlib only, no extra packages):
  stimuli/placeholder/happy.wav  - major mode (C major), fast tempo (140 BPM)
  stimuli/placeholder/scary.wav  - minor mode (A minor), slow tempo (55 BPM), low & dissonant

These are only for testing the experiment. For the real study it is
recommended to replace them with validated musical excerpts
(keep the same file names, or change the paths in experiment.py).
"""
import math
import os
import random
import struct
import wave

SR = 22050          # sample rate
DURATION = 90.0     # seconds (longer than a 75 s block; the file also loops)
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stimuli", "placeholder")


def midi_to_hz(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def render(notes, total_dur):
    """notes: list of (start_s, dur_s, midi, amp, kind)."""
    n = int(SR * total_dur)
    buf = [0.0] * n
    for start, dur, midi, amp, kind in notes:
        f = midi_to_hz(midi)
        s0 = int(start * SR)
        length = int(dur * SR)
        w = 2 * math.pi * f / SR
        for i in range(length):
            idx = s0 + i
            if idx >= n:
                break
            t = i / SR
            if kind == "pluck":            # bright, quickly decaying
                env = math.exp(-t * 6.0) * min(1.0, t * 200)
                v = math.sin(w * i) + 0.4 * math.sin(2 * w * i) + 0.15 * math.sin(3 * w * i)
            else:                           # "pad": slow swell, tremolo
                att = min(1.0, t / (dur * 0.4))
                rel = min(1.0, (dur - t) / (dur * 0.3))
                env = att * rel * (0.7 + 0.3 * math.sin(2 * math.pi * 5.5 * t))
                v = math.sin(w * i) + 0.3 * math.sin(2 * w * i + 0.5)
            buf[idx] += amp * env * v
    peak = max(abs(x) for x in buf) or 1.0
    return [x / peak * 0.8 for x in buf]


def save(path, samples):
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(b"".join(struct.pack("<h", int(x * 32767)) for x in samples))


def happy():
    bpm = 140
    eighth = 60.0 / bpm / 2
    # I - V - vi - IV in C major (root midi notes + major/minor triads)
    chords = [(60, [0, 4, 7]), (67, [0, 4, 7]), (69, [0, 3, 7]), (65, [0, 4, 7])]
    notes, t, k = [], 0.0, 0
    while t < DURATION:
        root, tri = chords[(k // 8) % 4]
        pattern = [0, 1, 2, 1, 0, 2, 1, 2]
        deg = tri[pattern[k % 8]]
        notes.append((t, eighth * 2, root + 12 + deg, 0.5, "pluck"))      # melody/arpeggio
        if k % 2 == 0:
            notes.append((t, eighth * 2, root - 12, 0.6, "pluck"))       # bass on beats
        t += eighth
        k += 1
    return render(notes, DURATION)


def scary():
    bpm = 55
    beat = 60.0 / bpm
    random.seed(3)
    notes, t = [], 0.0
    # low A-minor drone with semitone clashes (A, Bb, E, F)
    while t < DURATION:
        notes.append((t, beat * 4, 33, 0.7, "pad"))                      # A1 drone
        notes.append((t, beat * 4, 45, 0.4, "pad"))                      # A2
        notes.append((t + beat, beat * 3, random.choice([46, 48, 53]), 0.35, "pad"))  # Bb/C/F clash
        notes.append((t + beat * 2, beat * 2, random.choice([57, 58, 60]), 0.25, "pad"))
        t += beat * 4
    return render(notes, DURATION)


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    print("Rendering happy.wav ...")
    save(os.path.join(OUT_DIR, "happy.wav"), happy())
    print("Rendering scary.wav ...")
    save(os.path.join(OUT_DIR, "scary.wav"), scary())
    print("Done ->", OUT_DIR)
