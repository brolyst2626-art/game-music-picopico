#!/usr/bin/env python3
"""Generate short, soft pico-pico sound effects for the room, using NumPy.

A companion to generate_bgm.py: same sample rate and WAV writer style,
but each effect is a fraction of a second long. Run:

    python generate_se.py

Outputs (into assets/se/ by default):
    pet.wav      - soft round blip for petting
    fortune.wav  - small bell chime for the daily fortune draw
    sparkle.wav  - rising sparkle arpeggio for changing outfits
    tap.wav      - tiny pico click for buttons
    sleep.wav    - two quiet descending tones for sleep mode
    happy.wav    - two-note hop for happy reactions
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np

SAMPLE_RATE = 22050


def midi_hz(note: int) -> float:
    return 440.0 * (2.0 ** ((note - 69) / 12.0))


def new_track(seconds: float) -> np.ndarray:
    return np.zeros((int(seconds * SAMPLE_RATE), 2), dtype=np.float32)


def add_tone(track: np.ndarray, freq_start: float, freq_end: float,
             start: float, duration: float, amplitude: float,
             decay: float, pan: float = 0.0, fm: bool = False) -> None:
    """Add one soft tone. Frequency glides from freq_start to freq_end."""
    first = max(0, int(start * SAMPLE_RATE))
    count = min(int(duration * SAMPLE_RATE), len(track) - first)
    if count <= 0:
        return

    t = np.arange(count, dtype=np.float32) / SAMPLE_RATE
    glide = freq_start + (freq_end - freq_start) * (t / max(duration, 1e-6))
    phase = 2 * np.pi * np.cumsum(glide) / SAMPLE_RATE
    envelope = np.minimum(1.0, t / 0.012) * np.exp(-decay * t)

    if fm:
        index = 2.0 * np.exp(-3.0 * t)
        signal = np.sin(phase + index * np.sin(phase * 2.01))
        signal += 0.15 * np.sin(phase * 2)
        signal /= 1.15
    else:
        signal = np.sin(phase) + 0.18 * np.sin(phase * 2)
        signal /= 1.18

    mono = amplitude * envelope * signal
    left = math.sqrt((1.0 - pan) * 0.5)
    right = math.sqrt((1.0 + pan) * 0.5)
    track[first:first + count, 0] += mono * left
    track[first:first + count, 1] += mono * right


def finish(track: np.ndarray, peak_target: float = 0.7) -> np.ndarray:
    peak = float(np.max(np.abs(track)))
    if peak > 0:
        track *= peak_target / peak
    return np.clip(track, -1.0, 1.0)


def make_pet() -> np.ndarray:
    # A round "poko": pitch falls gently, like a soft wooden tap.
    track = new_track(0.30)
    add_tone(track, 660.0, 430.0, 0.0, 0.22, 0.8, 14.0)
    return finish(track)


def make_fortune() -> np.ndarray:
    # A small shrine-bell "chirin": one bell, then a softer higher one.
    track = new_track(0.90)
    add_tone(track, midi_hz(103), midi_hz(103), 0.0, 0.80, 0.65, 5.0, fm=True)
    add_tone(track, midi_hz(110), midi_hz(110), 0.14, 0.70, 0.4, 6.0,
             pan=0.15, fm=True)
    return finish(track)


def make_sparkle() -> np.ndarray:
    # Four quick rising pico notes, like a little twinkle.
    track = new_track(0.70)
    for step, note in enumerate([84, 88, 91, 96]):
        add_tone(track, midi_hz(note), midi_hz(note), step * 0.09, 0.30,
                 0.55, 9.0, pan=-0.2 if step % 2 == 0 else 0.2, fm=True)
    return finish(track)


def make_tap() -> np.ndarray:
    # The tiniest UI click: one short pico.
    track = new_track(0.12)
    add_tone(track, 1250.0, 1100.0, 0.0, 0.07, 0.6, 40.0)
    return finish(track, peak_target=0.5)


def make_sleep() -> np.ndarray:
    # Two slow, quiet tones going down, like a yawn.
    track = new_track(1.40)
    add_tone(track, midi_hz(69), midi_hz(69), 0.0, 0.70, 0.45, 3.0)
    add_tone(track, midi_hz(64), midi_hz(64), 0.45, 0.85, 0.4, 2.6)
    return finish(track, peak_target=0.55)


def make_happy() -> np.ndarray:
    # A two-note hop: do -> sol, bright and short.
    track = new_track(0.40)
    add_tone(track, midi_hz(84), midi_hz(84), 0.0, 0.16, 0.6, 12.0, fm=True)
    add_tone(track, midi_hz(91), midi_hz(91), 0.11, 0.24, 0.6, 10.0,
             pan=0.1, fm=True)
    return finish(track)


EFFECTS = {
    "pet": make_pet,
    "fortune": make_fortune,
    "sparkle": make_sparkle,
    "tap": make_tap,
    "sleep": make_sleep,
    "happy": make_happy,
}


def write_wav(path: Path, audio: np.ndarray) -> None:
    import wave

    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = (audio * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(pcm.tobytes())


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create short pico-pico sound effects for the room.")
    parser.add_argument("--output-dir", type=Path, default=Path("assets/se"))
    parser.add_argument("--only", choices=sorted(EFFECTS), default=None,
                        help="Generate just one effect by name.")
    args = parser.parse_args()

    names = [args.only] if args.only else sorted(EFFECTS)
    for name in names:
        audio = EFFECTS[name]()
        out = args.output_dir / f"{name}.wav"
        write_wav(out, audio)
        print(f"Created {out} ({len(audio) / SAMPLE_RATE:.2f} seconds)")


if __name__ == "__main__":
    main()
