#!/usr/bin/env python3
"""Generate a soft, 60-second, loopable FM-pico BGM using NumPy."""

from __future__ import annotations

import argparse
import math
import wave
from pathlib import Path

import numpy as np

SAMPLE_RATE = 22050
BPM = 72
BEAT = 60.0 / BPM
BAR = BEAT * 4
BARS = 18  # 18 bars at 72 BPM = 60 seconds

# A warm A-minor-centered progression.
CHORDS = [
    (45, [57, 60, 64, 67]),
    (41, [53, 57, 60, 64]),
    (36, [60, 64, 67, 74]),
    (43, [55, 59, 62, 64]),
]


def midi_hz(note: int) -> float:
    return 440.0 * (2.0 ** ((note - 69) / 12.0))


def add_note(track: np.ndarray, note: int, start: float, duration: float,
             amplitude: float, voice: str, pan: float = 0.0) -> None:
    first = max(0, int(start * SAMPLE_RATE))
    count = min(int(duration * SAMPLE_RATE), len(track) - first)
    if count <= 0:
        return

    t = np.arange(count, dtype=np.float32) / SAMPLE_RATE
    frequency = midi_hz(note)
    attack = np.minimum(1.0, t / (0.45 if voice == "pad" else 0.025))

    if voice == "pad":
        release = np.minimum(1.0, np.maximum(0.0, (duration - t) / 0.8))
        envelope = attack * release
        signal = (
            np.sin(2 * np.pi * frequency * t)
            + 0.48 * np.sin(2 * np.pi * frequency * 1.003 * t + 0.2)
            + 0.22 * np.sin(2 * np.pi * frequency * 2 * t)
        ) / 1.7
    elif voice == "bass":
        envelope = attack * np.exp(-2.8 * t)
        signal = np.sin(2 * np.pi * frequency * t)
    else:
        envelope = attack * np.exp(-2.0 * t)
        index = 2.2 * np.exp(-2.0 * t)
        phase = 2 * np.pi * frequency * t
        signal = np.sin(phase + index * np.sin(2 * np.pi * frequency * 2.01 * t))
        signal += 0.18 * np.sin(phase * 2)
        signal /= 1.18

    mono = amplitude * envelope * signal
    left = math.sqrt((1.0 - pan) * 0.5)
    right = math.sqrt((1.0 + pan) * 0.5)
    track[first:first + count, 0] += mono * left
    track[first:first + count, 1] += mono * right


def compose() -> np.ndarray:
    total_seconds = BAR * BARS
    music = np.zeros((int(total_seconds * SAMPLE_RATE), 2), dtype=np.float32)

    for bar_index in range(BARS):
        root, chord = CHORDS[bar_index % len(CHORDS)]
        start = bar_index * BAR

        for index, note in enumerate(chord):
            add_note(music, note, start, BAR + 0.25, 0.055,
                     "pad", pan=(index - 1.5) * 0.12)

        add_note(music, root - 12, start, 1.5, 0.070, "bass", pan=-0.08)
        add_note(music, root - 12, start + 2 * BEAT, 1.15, 0.042, "bass", pan=0.08)

    # Sparse pico-pico arpeggios.
    for bar_index in range(BARS):
        _, chord = CHORDS[bar_index % len(CHORDS)]
        pattern = [0, 2, 1, 3, 2, 1, 3, 1]
        for step, chord_index in enumerate(pattern):
            start = bar_index * BAR + step * (BEAT / 2)
            add_note(music, chord[chord_index] + 12, start, 0.46,
                     0.072, "fm", pan=-0.28 if step % 2 == 0 else 0.28)

    # A simple repeating high melody, with quiet alternation by phrase.
    motif = [
        (0.0, 76), (1.5, 79), (3.0, 81), (5.0, 79),
        (7.0, 76), (9.0, 72), (11.0, 76), (14.0, 79),
    ]
    motif_bars = 4
    motif_duration = motif_bars * BAR

    for phrase in range(BARS // motif_bars):
        for beat_offset, note in motif:
            start = phrase * motif_duration + beat_offset * BEAT
            if start < (phrase + 1) * motif_duration - 0.5:
                add_note(music, note, start, 0.72, 0.060, "fm",
                         pan=0.12 if phrase % 2 == 0 else -0.12)

    # Short equal-power seam crossfade for seamless looping.
    crossfade_frames = int(0.25 * SAMPLE_RATE)
    fade = np.linspace(0.0, 1.0, crossfade_frames, dtype=np.float32)[:, None]
    seam = music[-crossfade_frames:] * (1.0 - fade) + music[:crossfade_frames] * fade
    loop = np.concatenate((music[crossfade_frames:-crossfade_frames], seam), axis=0)

    peak = float(np.max(np.abs(loop)))
    if peak > 0:
        loop *= 0.82 / peak
    return np.clip(loop, -1.0, 1.0)


def write_wav(path: Path, audio: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = (audio * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(pcm.tobytes())


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a 60-second, healing FM-pico loop.")
    parser.add_argument("--output", type=Path,
                        default=Path("assets/healing_touch_loop_60s.wav"))
    args = parser.parse_args()
    audio = compose()
    write_wav(args.output, audio)
    print(f"Created {args.output} ({len(audio) / SAMPLE_RATE:.1f} seconds, stereo WAV)")


if __name__ == "__main__":
    main()
