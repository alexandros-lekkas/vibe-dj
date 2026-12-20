"""A deterministic six-part synthesizer and multitrack MIDI writer."""

import subprocess
from functools import lru_cache

import mido
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

from music import KITS, LIBRARY, ROOT, names
from sequence import DRUMS, PROGRAMS, events

SR = 44100


def voice(part, n, d, rng):
    t = np.arange(round(SR * (d + 0.32))) / SR
    tau = 2 * np.pi
    if part == "kick":
        x = 0.79 * np.sin(tau * (49 * t + 3.9 * (1 - np.exp(-42 * t)))) * np.exp(-8 * t)
    elif part in DRUMS:
        clap = part == "clap"
        noise = sosfilt(
            butter(2, 1200 if clap else 7200, "highpass", fs=SR, output="sos"),
            rng.standard_normal(len(t)),
        )
        if clap:
            env = 0.52 * np.exp(-16 * t)
            for delay in (0, 0.012, 0.026):
                env += np.exp(-220 * np.abs(t - delay))
            x = 0.15 * noise * env
        else:
            x = 0.098 * noise * np.exp(-t * (18 if n == 46 else 56))
    else:
        p = tau * 440 * 2 ** ((n - 69) / 12) * t
        if part == "bass":
            x = 0.44 * np.tanh(
                1.2 * np.sin(p) + 0.39 * np.sin(2 * p) + 0.17 * np.sin(3 * p)
            )
            x *= np.exp(-1.5 * t)
        elif part == "keys":
            x = 0.106 * (
                np.sin(p + 0.85 * np.sin(2 * p) * np.exp(-9 * t))
                + 0.48 * np.sin(p * 1.003)
            )
            x *= np.exp(-2.4 * t)
        else:
            p += 0.053 * np.sin(tau * 5 * t)
            x = 0.24 * (
                np.sin(p + 1.55 * np.sin(p) * np.exp(-12 * t))
                + 0.42 * np.sin(p * 0.997)
                + 0.18 * np.sin(2 * p)
            )
            x *= 0.56 + 0.44 * np.exp(-6 * t)
        x *= np.minimum(1, t / 0.006) * np.exp(
            -np.maximum(t - d, 0) * (45 if part == "bass" else 15)
        )
    return x * np.clip((t[-1] - t) * 100, 0, 1)


@lru_cache(maxsize=64)
def pcm(source):
    return np.frombuffer(
        subprocess.check_output(
            [
                "ffmpeg",
                "-nostdin",
                "-loglevel",
                "error",
                "-i",
                source,
                "-ar",
                str(SR),
                "-ac",
                "1",
                "-f",
                "f32le",
                "-",
            ]
        ),
        dtype="<f4",
    )


def sound(song, part, n, d, rng):
    choice = song.get("instruments", {}).get(part)
    if choice:
        name, root, level = LIBRARY[choice]
    else:
        patch = {
            "kick": 0,
            "clap": 1,
            "hats": 3 if n == 46 else 2,
            "bass": 4,
            "keys": 5,
            "lead": 6,
        }[part]
        name, root, level = KITS[song.get("genre", "House")][patch]
    source = ROOT / "samples" / (name + ".flac")
    if not source.is_file():
        return voice(part, n, d, rng)
    clip = pcm(source)
    if not root:
        return clip * level
    t = np.arange(round((d + 0.32) * SR)) / SR
    x = (
        np.interp(t * SR * 2 ** ((n - root) / 12), np.arange(len(clip)), clip, right=0)
        * level
    )
    if part == "bass":
        x += (
            0.145
            * np.sin(2 * np.pi * 440 * 2 ** ((n - 69) / 12) * t)
            * np.minimum(1, t * 220)
            * np.exp(-2 * t)
        )
    return x * np.exp(-np.maximum(0, t - d) * (53 if part == "bass" else 19))


def render(song, out):
    if len(song["chords"]) != song["bars"] or not song["sections"]:
        raise ValueError("Supply one chord per bar and at least one section.")
    step = 15 / song["bpm"]
    size = round(SR * (song["bars"] * 16 * len(song["sections"]) * step + 1.6))
    midi = mido.MidiFile(ticks_per_beat=480)
    midi.add_track().append(
        mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(song["bpm"]))
    )

    def tick(i):
        return round(120 * (i + (song.get("swing", 0) if i % 2 else 0)))

    parts = names(song)
    duck = np.ones(size, dtype=np.float32)
    mix = np.zeros((size, 2), dtype=np.float32)
    for part in parts:
        rng = np.random.default_rng(73)
        is_drum = (
            part in DRUMS
            or LIBRARY.get(song.get("instruments", {}).get(part), [None, 1])[1] == 0
        )
        melodic = [i for i in range(16) if i != 9]
        channel = 9 if is_drum else melodic[parts.index(part) % 15]
        track = midi.add_track(part)
        if part in PROGRAMS:
            track.append(
                mido.Message("program_change", channel=channel, program=PROGRAMS[part])
            )
        data = np.zeros_like(mix)
        messages = []
        for start, length, n, v in events(song, part):
            a, b = tick(start), tick(start + length)
            pos = round(a / 120 * step * SR)
            wave = sound(song, part, n, (b - a) / 120 * step, rng) * v
            if part == "kick":
                tail = duck[pos : pos + int(0.4 * SR)]
                tail[:] = 1 - 0.64 * min(
                    1, v * song.get("gain", {}).get("kick", 1)
                ) * np.exp(-np.arange(len(tail)) / (SR * 0.068))
            if part == "hats":
                data[pos:] *= 0
            pan = 0.26 * np.sin(n) if part == "keys" else 0.1 if part == "hats" else 0
            if parts.index(part) >= 6:
                pan = 0.24 * np.sin(parts.index(part) * 2.1)
            end = min(size, pos + len(wave))
            data[pos:end, 0] += wave[: end - pos] * (1 - pan)
            data[pos:end, 1] += wave[: end - pos] * (1 + pan)
            messages.extend([(a, 1, n, round(v * 112)), (b, 0, n, 0)])
        last = 0
        for time, on, n, velocity in sorted(messages):
            track.append(
                mido.Message(
                    "note_on" if on else "note_off",
                    note=n,
                    velocity=velocity,
                    time=time - last,
                    channel=channel,
                )
            )
            last = time
        if part in ("keys", "lead"):
            for beats, side, level in [(3, 0, 0.23), (6, 1, 0.15), (9, 0, 0.07)]:
                lag = round(step * beats * SR)
                data[lag:, side] += level * data[:-lag, 1 - side]
        data *= song.get("gain", {}).get(part, 1)
        if part == "bass":
            data *= duck[:, None]
        mix += data
        wavfile.write(out / f"{part}.wav", SR, data)
        del data
    midi.save(out / "song.mid")
    peak = float(np.max(np.abs(mix)))
    if not peak:
        raise ValueError("Empty mix. Check sections and gains.")
    gain = 0.88 / max(peak, 0.01)
    for part in parts:
        _, stem = wavfile.read(out / f"{part}.wav")
        stem *= gain
        wavfile.write(out / f"{part}.wav", SR, stem)
        del stem
    wavfile.write(out / "mix.wav", SR, np.rint(mix * (gain * 32767)).astype("<i2"))
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-y",
            "-i",
            str(out / "mix.wav"),
            "-b:a",
            "256k",
            str(out / ".rendering.mp3"),
        ],
        check=True,
    )
    (out / ".rendering.mp3").replace(out / "mix.mp3")
