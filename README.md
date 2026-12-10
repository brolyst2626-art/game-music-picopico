# Game Music Picopico

A small original BGM generator for the cozy character-interaction screen shown in the project reference.

## Sound

- 60-second loop at 72 BPM
- 18 bars / 4.44 seconds per bar
- Gentle healing mood centered on A minor
- Soft FM-inspired pico-pico bells
- Warm pad, quiet bass, no drums
- Stereo 16-bit WAV
- Short equal-power crossfade at the loop seam

The tune is synthesized locally with NumPy and does not use external samples.

## Generate

Python 3.9 or newer and NumPy are required.

```bash
python -m pip install numpy
python generate_bgm.py
```

The default output is `assets/healing_touch_loop_60s.wav`.

```bash
python generate_bgm.py --output assets/healing_touch_loop_60s.wav
```

The generated file is not currently committed; run the script after cloning or in GitHub Actions to create it.
