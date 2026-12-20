"""Original synthesized percussion, with no input recordings or soundfonts."""

import subprocess
import tempfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from math import tau
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

RATE = 44100

# Bottom frequency in Hz, drop in cycles, decay in seconds, beater, saturation
KICKS = {
    "sub": (42, 1.7, 0.27, 0.08, 1.1),
    "club": (52, 3.4, 0.108, 0.21, 1.7),
    "felt": (66, 1.5, 0.082, 0.09, 0.8),
    "tape": (55, 1.8, 0.10, 0.12, 2.4),
    "punch": (56, 4.8, 0.079, 0.32, 1.85),
    "warehouse": (46, 3.6, 0.151, 0.24, 3.8),
    "tight": (69, 2.6, 0.055, 0.28, 1.4),
    "room": (62, 1.9, 0.111, 0.39, 1.2),
    "dust": (58, 1.3, 0.091, 0.12, 2.1),
    "stomp": (49, 4.5, 0.081, 0.48, 3.0),
    "air": (50, 2.2, 0.124, 0.05, 0.76),
    "log": (45, 5.9, 0.175, 0.13, 1.9),
}

# Fundamental, decay, shell to wire balance, wire cutoff
SNARES = {
    "pocket": (193, 0.048, 0.88, 1500),
    "break": (214, 0.063, 0.71, 2300),
    "dub": (287, 0.105, 1.36, 850),
    "crunch": (157, 0.073, 0.59, 1300),
    "brush": (192, 0.116, 0.17, 510),
    "stadium": (168, 0.147, 1.09, 1200),
    "piccolo": (338, 0.042, 1.22, 2400),
    "rattle": (235, 0.091, 0.41, 3250),
}
# Number of palms, spacing in seconds, tail decay, lower edge
CLAPS = {
    "palm": (3, 0.009, 0.042, 850),
    "stack": (4, 0.008, 0.064, 1130),
    "crowd": (8, 0.007, 0.119, 640),
    "snap": (2, 0.004, 0.027, 1850),
    "gated": (5, 0.009, 0.14, 1050),
}
# Metallic partial mix, lower edge, open decay, closed decay
HATS = {
    "glass": (0.52, 7800, 0.11, 0.016),
    "silk": (0.08, 6300, 0.087, 0.021),
    "dust": (0.15, 4200, 0.073, 0.029),
    "splash": (0.44, 5100, 0.156, 0.04),
    "wire": (0.73, 7200, 0.09, 0.017),
    "tight": (0.18, 9000, 0.053, 0.011),
    "rust": (0.69, 3800, 0.12, 0.023),
    "vinyl": (0.31, 5700, 0.128, 0.033),
}

# Fundamental, second mode ratio, decay, pitch bend in cycles
SKINS = {
    "floor-tom": (84, 1.58, 0.18, 1.6),
    "mid-tom": (125, 1.58, 0.133, 1.85),
    "rack-tom": (168, 1.55, 0.112, 1.93),
    "timbale": (327, 1.44, 0.072, 0.74),
    "bongo-high": (398, 1.57, 0.045, 1.45),
    "bongo-low": (268, 1.54, 0.064, 1.2),
    "tabla": (192, 2.01, 0.12, 2.9),
    "djembe": (143, 1.71, 0.084, 1.22),
}
BLOCKS = {
    "drumstick": (1830, 1.38, 0.009),
    "clave": (2310, 1.71, 0.018),
    "woodblock": (910, 1.44, 0.025),
    "marimba-block": (525, 4.04, 0.071),
    "cowbell": (542, 1.482, 0.118),
    "agogo": (797, 1.254, 0.15),
}
SHAKERS = {
    "cabasa": (7100, 0.006, 0.028),
    "maracas": (4850, 0.016, 0.036),
    "seed-shaker": (3200, 0.022, 0.05),
    "tambourine": (6100, 0.002, 0.092),
}
CYMBALS = {
    "splash-cymbal": (3600, 0.24),
    "dark-ride": (1700, 0.45),
    "china-crash": (2200, 0.35),
    "reverse-crash": (3200, 0.38),
    "gong": (138, 0.54),
}


def names():
    for family, suffix in (
        (KICKS, "-kick"),
        (SNARES, "-snare"),
        (CLAPS, "-clap"),
        (HATS, "-closed"),
        (HATS, "-open"),
        (SKINS, ""),
        (BLOCKS, ""),
        (SHAKERS, ""),
        (CYMBALS, ""),
    ):
        for voice in family:
            yield voice + suffix


def hit(name):
    """Create one mono hit. Seeds are independent of generation order."""
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    base, _, kind = name.rpartition("-")

    def band(lo, hi=17400):
        signal = rng.standard_normal(len(t))
        filt = butter(2, (lo, hi), "bandpass", fs=RATE, output="sos")
        filtered = sosfilt(filt, signal)
        return filtered / filtered.std()

    def metal(lo):
        # Dense, inharmonic partials with individual decay times.
        freqs = np.geomspace(lo, min(18200, lo * 8), 26) * rng.uniform(0.97, 1.03, 26)
        return sum(
            np.sin(tau * f * t + rng.uniform(0, tau)) * np.exp(-t * rng.uniform(0, 5))
            for f in freqs
        ) / np.sqrt(len(freqs) / 2)

    def clock(decay):
        return np.arange(round(RATE * min(2.5, 6 * decay))) / RATE

    # Energy targets below are RMS over an equivalent 100 ms window before
    # applying library gains. Leave headroom for unusually peaky transients.
    if kind == "kick":
        f, drop, decay, click, drive = KICKS[base]
        t = clock(decay)
        bend = 0.045 if base == "log" else 0.014
        phase = tau * (f * t + drop * (1 - np.exp(-t / bend)))
        shell = np.sin(phase) + 0.21 * np.sin(2 * phase) * np.exp(-t * 13)
        shell += click * band(900, 6400) * np.exp(-t * 240)
        if base in ("felt", "room", "stomp"):
            shell += 0.43 * np.sin(1.55 * phase) * np.exp(-t * 23)
        x = np.tanh(drive * shell) * np.exp(-t / decay)
        target = 0.345
    elif kind == "snare":
        f, decay, body, lo = SNARES[base]
        t = clock(decay)
        phase = tau * (f * t + 0.65 * (1 - np.exp(-t * 123)))
        shell = np.sin(phase) + 0.4 * np.sin(phase * 1.631)
        wires = band(lo, 12900) * (1 + 0.32 * np.sin(phase))
        x = (wires + body * shell * np.exp(-t * 8)) * np.exp(-t / decay)
        if base == "brush":
            x *= 1 - np.exp(-t * 76)
        if base == "crunch":
            x = np.tanh(2.4 * x)
        target = 0.187
    elif kind == "clap":
        count, spacing, decay, lo = CLAPS[base]
        t = clock(decay)
        env = sum(np.exp(-np.abs(t - i * spacing) * 460) for i in range(count))
        x = band(lo, 3700 + lo) * env + 0.39 * band(lo, 9300) * np.exp(-t / decay)
        if base == "gated":
            x *= np.clip((0.17 - t) * 110, 0, 1)
        target = 0.198
    elif kind in ("closed", "open"):
        mix, lo, opened, closed = HATS[base]
        t = clock(opened if kind == "open" else closed)
        x = mix * metal(lo) + (1 - mix) * band(lo)
        x *= np.exp(-t / (opened if kind == "open" else closed))
        target = 0.245 if kind == "open" else 0.154
    elif name in SKINS:
        f, ratio, decay, drop = SKINS[name]
        t = clock(decay)
        phase = tau * (f * t + drop * (1 - np.exp(-t * 67)))
        x = np.sin(phase) + 0.55 * np.sin(phase * ratio) * np.exp(-9 * t)
        x += 0.34 * band(850, 8800) * np.exp(-185 * t)
        x *= np.exp(-t / decay)
        target = 0.291
    elif name in BLOCKS:
        f, ratio, decay = BLOCKS[name]
        t = clock(decay)
        partials = np.sin(tau * f * t) + 0.78 * np.sin(tau * f * ratio * t)
        x = np.tanh(1.4 * partials) * np.exp(-t / decay)
        x += 0.27 * band(1800) * np.exp(-500 * t)
        target = 0.155
    elif name in SHAKERS:
        lo, attack, decay = SHAKERS[name]
        t = clock(decay)
        env = (1 - np.exp(-t / attack)) * np.exp(-t / decay)
        x = band(lo) * env
        if name == "tambourine":
            x += 1.38 * metal(lo) * (env + np.roll(env, 950))
        target = 0.135
    else:
        lo, decay = CYMBALS[name]
        t = clock(decay)
        x = metal(lo) + (0.034 if name == "gong" else 0.91) * band(lo)
        if name == "dark-ride":
            x += 1.62 * np.sin(tau * 2757 * t) * np.exp(-18 * t)
        x *= np.exp(-t / decay)
        if name == "reverse-crash":
            x = x[::-1].copy()
        target = 0.235
    x *= np.minimum(t / 0.00035, 1) * np.minimum((t[-1] - t) / 0.012, 1)
    return x * min(0.94 / abs(x).max(), target / np.sqrt(np.sum(x * x) / (0.1 * RATE)))


def install_percussion(dest: Path):
    dest.mkdir(exist_ok=True, parents=True)

    def save(name):
        path = dest / f"vd-{name}.flac"
        if path.exists():
            return
        with tempfile.TemporaryDirectory(dir=dest) as tmp:
            out = Path(tmp) / path.name
            subprocess.run(
                [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-f",
                    "f32le",
                    "-ar",
                    str(RATE),
                    "-ac",
                    "1",
                    "-i",
                    "pipe:0",
                    "-sample_fmt",
                    "s16",
                    out,
                ],
                input=hit(name).astype("<f4").tobytes(),
                check=True,
            )
            out.replace(path)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(save, names()))


if __name__ == "__main__":
    install_percussion(Path(__file__).parent / "samples")
