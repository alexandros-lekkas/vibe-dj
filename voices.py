"""Original pitched patches. All oscillators start from phase and MIDI pitch."""

import numpy as np
from numpy import exp, sin, tanh

RATE = 44100
TAU = 2 * np.pi

# (ratio, level, decay per second). Non-integer resonances model struck solids.
RESONANCES = {
    "kalimba": [(1, 1, 3), (2, 0.25, 6), (5.8, 0.38, 15), (9.2, 0.15, 35)],
    "steel-pan": [(1, 1, 2), (2, 0.72, 3), (3.03, 0.47, 6), (4.87, 0.3, 10)],
    "crystal-bell": [(1, 1, 0.7), (2.72, 0.6, 1.6), (5.32, 0.27, 4), (8.93, 0.19, 3)],
    "music-box": [(1, 1, 2.7), (2.01, 0.12, 3), (6.23, 0.24, 9), (17.38, 0.22, 52)],
    "wood-pluck": [(1, 1, 12), (2, 0.18, 20), (2.74, 0.4, 31), (5.1, 0.45, 58)],
    "harp-pluck": [
        (1, 1, 1.3),
        (2, 0.53, 2.8),
        (3, 0.34, 4),
        (5, 0.24, 7),
        (7, 0.12, 13),
    ],
    "muted-pluck": [(1, 1, 18), (2, 0.56, 22), (3, 0.37, 34), (6, 0.3, 42)],
    "chime": [
        (1, 1, 0.8),
        (2, 0.34, 1),
        (3.01, 0.65, 1),
        (4.2, 0.33, 3),
        (5.45, 0.4, 4),
    ],
    "balafon": [(1, 1, 7), (4, 0.51, 22), (9.6, 0.36, 30), (12.4, 0.15, 51)],
    "dulcimer": [
        (1, 1, 1.7),
        (1.004, 0.66, 1.8),
        (2, 0.65, 2),
        (3, 0.4, 2.9),
        (6, 0.35, 4),
        (9, 0.18, 6),
    ],
}

# Relative drawbar levels, ordered by harmonic.
DRAWBARS = {
    "drawbar-organ": [1, 0.74, 0.76, 0, 0, 0.22],
    "gospel-organ": [1, 0.26, 0.41, 0.77, 0.04, 0.35, 0, 0.54],
    "reed-organ": [1, 0.18, 0.57, 0.26, 0.38, 0, 0.32, 0.18, 0.21],
    "rock-organ": [1, 1, 1, 0.5, 0.61, 0.8, 0, 0.17],
    "cathedral-organ": [1, 0.83, 0.13, 0.46, 0, 0, 0, 0.3],
}


def synthesize(slug, root):
    """Render a reference note, including motion within the held note."""
    name = slug.removeprefix("wave-")
    pad = name.endswith("-pad") or name in {
        "tape-strings",
        "analog-strings",
        "slow-brass",
    }
    seconds = 5 if pad else 3
    t = np.arange(RATE * seconds) / RATE
    freq = 440 * 2 ** ((root - 69) / 12)
    p = TAU * freq * t
    attack = 0.003
    if pad:
        attack = 0.12
        p += 0.16 * sin(TAU * 0.61 * t) + 0.04 * sin(TAU * 4.79 * t)
    elif name.endswith("-lead"):
        p += 0.07 * sin(TAU * 5.2 * t) * (1 - exp(-5 * t))

    def wave(phase, harmonics, *, odd=False, decay=0):
        # Band-limit at source and close the filter by damping upper partials.
        return sum(
            sin(h * phase) / h * (exp(-decay * (h - 1) * t) if decay else 1)
            for h in range(1, harmonics + 1, 2 if odd else 1)
        )

    def unison(harmonics, spread=0.005, **kwargs):
        return (
            wave(p, harmonics, **kwargs)
            + 0.66 * wave(p * (1 - spread) + 1.1, harmonics, **kwargs)
            + 0.61 * wave(p * (1 + spread) + 2.3, harmonics, **kwargs)
        )

    def fm(ratio, depth, decay):
        return sin(p + depth * exp(-decay * t) * sin(p * ratio))

    if name in RESONANCES:
        attack = 0.0008
        x = sum(
            level * sin(p * ratio) * exp(-d * t) for ratio, level, d in RESONANCES[name]
        )
        if name == "balafon":
            x = tanh(x * 1.9) * (1 + 0.1 * sin(p * 8))
    elif name in DRAWBARS:
        attack = 0.04 if name == "cathedral-organ" else 0.004
        p += 0.045 * sin(TAU * 6.1 * t)
        x = sum(amp * sin(p * h) for h, amp in enumerate(DRAWBARS[name], 1) if amp)
        x *= 1 + 0.085 * sin(TAU * 6.1 * t)
        if name == "rock-organ":
            x = tanh(1.65 * x)
        if name == "gospel-organ":
            x += 1.2 * sin(3 * p) * exp(-12 * t)
    elif name == "sub-bass":
        x = (sin(p) + 0.14 * sin(2 * p)) * exp(-0.25 * t)
    elif name == "808-bass":
        x = tanh(1.65 * sin(p - 7 * exp(-51 * t))) * exp(-1.85 * t)
    elif name == "acid-bass":
        x = tanh(1.7 * (wave(p, 28, decay=0.63) + 0.55 * sin(2 * p - 9 * exp(-8 * t))))
    elif name == "reese-bass":
        x = tanh(0.86 * unison(11, 0.014) + 0.62 * sin(p))
    elif name == "rubber-bass":
        x = tanh(1.4 * sin(p - 2.8 * exp(-34 * t)) + 0.58 * fm(2, 4, 15)) * exp(
            -2.6 * t
        )
    elif name == "fm-bass":
        x = (fm(3, 2.5, 6.4) + 0.52 * sin(p)) * exp(-1.5 * t)
    elif name == "pulse-bass":
        x = wave(p, 19, odd=True, decay=0.45) + 0.45 * sin(2 * p)
    elif name == "garage-bass":
        x = tanh(1.4 * (sin(p) + 0.8 * sin(2 * p) + 0.55 * fm(5, 1.8, 14))) * exp(
            -3.7 * t
        )
    elif name == "picked-synth-bass":
        x = (wave(p, 32, decay=1.05) + 0.23 * sin(13 * p) * exp(-40 * t)) * exp(
            -1.9 * t
        )
    elif name == "wobble-bass":
        x = tanh(1.3 * sin(p + (1 + sin(TAU * 3.5 * t)) * sin(3 * p))) + 0.72 * sin(p)
    elif name == "dub-bass":
        attack = 0.015
        x = tanh(1.4 * sin(p + 0.28 * sin(p))) * exp(-3.1 * t)
    elif name == "fuzz-bass":
        x = tanh(3.8 * (wave(p, 9) + 0.31 * sin(3.01 * p))) * exp(-0.75 * t)
    elif name == "suitcase-keys":
        x = (fm(1, 0.9, 3.7) + 0.19 * sin(10.8 * p) * exp(-13 * t)) * exp(-1.3 * t)
        x *= 1 + 0.14 * sin(TAU * 4.3 * t)
    elif name == "reed-keys":
        x = tanh(wave(p, 7, odd=True, decay=0.8) + 0.46 * sin(2 * p)) * exp(-2 * t)
    elif name == "fm-tines":
        x = (fm(1, 0.61, 4) + 0.4 * fm(7, 2.7, 6) * exp(-7 * t)) * exp(-1.1 * t)
    elif name == "worn-tape-keys":
        p += 0.44 * sin(TAU * 1.7 * t) + 0.09 * sin(TAU * 5.6 * t)
        x = tanh(unison(4, 0.002, decay=0.6)) * exp(-1.9 * t)
    elif name == "clavinet":
        x = tanh(wave(p, 23, decay=0.55) + 0.55 * sin(3 * p)) * exp(-5 * t)
    elif name == "celeste":
        x = (
            sin(p)
            + 0.54 * sin(3.97 * p) * exp(-8 * t)
            + 0.2 * sin(9.1 * p) * exp(-22 * t)
        ) * exp(-2.2 * t)
    elif name == "electric-grand":
        x = unison(11, 0.0013, decay=0.36) * exp(-1.5 * t)
    elif name == "velvet-pad":
        x = unison(4, 0.0026) + 0.7 * sin(p)
    elif name == "choir-pad":
        x = unison(3, 0.003, odd=True) + 0.34 * unison(5, 0.005) + 0.4 * sin(4.01 * p)
    elif name == "glass-pad":
        x = fm(2.01, 0.88, 0.4) + 0.49 * sin(3.998 * p) + 0.18 * sin(7.01 * p)
    elif name == "tape-strings":
        p += 0.2 * sin(TAU * 1.31 * t)
        x = unison(9, 0.004)
    elif name == "slow-brass":
        attack = 0.24
        x = tanh(unison(6) + (1 - exp(-3 * t)) * wave(2 * p, 8))
    elif name == "analog-strings":
        attack = 0.058
        x = unison(17, 0.007) + 0.35 * wave(p * 2.002, 9)
    elif name == "shimmer-pad":
        x = (
            unison(6)
            + (0.4 + 0.36 * sin(TAU * 0.87 * t)) * unison(13, 0.002, odd=True)
            + sin(4 * p)
        )
    elif name == "orbit-pad":
        x = sin(p + (1 + sin(TAU * 0.44 * t)) * sin(3 * p)) + 0.8 * sin(1.003 * p)
    elif name == "frost-pad":
        x = 0.85 * sin(p) + sin(2.003 * p) + 0.35 * sin(6 * p + sin(TAU * t))
    elif name == "ocean-pad":
        attack = 0.35
        x = unison(5, 0.001, odd=True) * (0.7 + 0.3 * sin(TAU * 0.36 * t))
    elif name == "saw-lead":
        x = wave(p, 19)
    elif name == "square-lead":
        x = wave(p, 23, odd=True)
    elif name == "supersaw":
        x = unison(21, 0.008) + 0.59 * unison(15, 0.016)
    elif name == "whistle-lead":
        x = sin(p - 0.95 * exp(-32 * t)) + 0.08 * sin(2 * p)
    elif name == "sync-lead":
        x = sin(3 * p + (3 * exp(-4.3 * t) + 1) * sin(p)) + 0.9 * sin(p)
    elif name == "octave-lead":
        x = wave(p, 10) + 0.72 * wave(2.001 * p, 8, odd=True)
    elif name == "theremin":
        attack = 0.05
        x = sin(p + 0.46 * sin(TAU * 5.4 * t) + 5 * exp(-22 * t))
    elif name == "chip-lead":
        x = wave(p, 20) - wave(p + np.pi / 2, 20)
    elif name == "acid-lead":
        x = tanh(1.5 * (wave(p, 18, decay=0.21) + 0.71 * fm(3, 3.4, 6)))
    elif name == "vocal-lead":
        x = (
            sin(p)
            + 0.69 * sin(2 * p)
            + 0.52 * sin(3 * p + sin(TAU * 1.1 * t))
            + 0.37 * sin(6 * p)
        )
    elif name == "trance-pluck":
        x = unison(21, 0.008, decay=1.2) * exp(-6 * t)
    elif name == "fm-mallet":
        x = fm(3.5, 2.4, 29) * exp(-5 * t)
    else:
        raise ValueError(f"Unknown patch {slug}")

    # Soft edges prevent pops even on one-shots with very fast attacks.
    return x * (1 - exp(-t / attack))
