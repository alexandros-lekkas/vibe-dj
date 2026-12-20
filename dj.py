"""Transcribe a monophonic recording, arrange a loop and print a mix."""

import argparse
import itertools
import json
import subprocess
from pathlib import Path

import numpy as np
import parselmouth
from scipy.ndimage import median_filter

from engine import render
from music import choose_key, expand, snap
from sequence import PARTS, PATTERNS


def detect(source):
    data = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-i",
            str(source.resolve()),
            "-t",
            "90",
            "-ar",
            "22050",
            "-ac",
            "1",
            "-f",
            "f32le",
            "-",
        ]
    )
    samples = np.frombuffer(data, dtype="<f4")
    if len(samples) < 4410:
        raise ValueError("Record at least a second of clear humming.")
    track = parselmouth.Sound(samples, 22050).to_pitch(
        time_step=0.01, pitch_floor=65, pitch_ceiling=1000
    )
    hz = track.selected_array["frequency"]
    pitches = median_filter(
        np.where(hz > 0, 69 + 12 * np.log2(np.maximum(hz, 1) / 440), 0), size=7
    )
    # Let sustained vibrato move slightly beyond a semitone boundary.
    held = 0
    labels = []
    for p in pitches:
        if abs(p - held) > 0.72:
            held = round(float(p))
        labels.append(held)
    spans = []
    i = 0
    for pitch, group in itertools.groupby(labels):
        end = i + len(list(group))
        if pitch and end - i >= 7:
            if spans and spans[-1][2] == pitch and i - spans[-1][1] <= 5:
                spans[-1][1] = end
            else:
                spans.append([i, end, pitch])
        i = end
    if not spans:
        raise ValueError("No stable notes found. Hum one line without backing music.")
    return spans


def harmonize(notes, bars):
    # Score all major scales (including their relative minors), then fit triads.
    scales = [[k + d for d in [0, 2, 4, 5, 7, 9, 11]] for k in range(12)]

    def score(chord, bar=None):
        return sum(
            length
            for start, length, n in notes
            if (bar is None or start // 16 == bar) and n % 12 in [p % 12 for p in chord]
        )

    scale = max(scales, key=score)
    chords = []
    for i in [5, 3, 0, 4, 1, 2]:
        root = 45 + (scale[i] - 45) % 12
        chords.append([root + (scale[(i + d) % 7] - root) % 12 for d in (0, 2, 4)])
    result = []
    for bar in range(bars):
        preferred = chords[bar % 4]
        result.append(
            max(
                chords,
                key=lambda c: (
                    score(c, bar) + 0.5 * (c == preferred) - 1 * (result[-1:] == [c])
                ),
            )
        )
    return result


def arrange(spans, bpm, bars):
    origin = spans[0][0]
    duration = (spans[-1][1] - origin) / 100
    unit = bpm / 1500 if bpm and bars is None else None
    if bars is None:
        bars = max(
            1,
            int(np.ceil((duration - 0.03) * bpm / 240))
            if bpm
            else round(duration * 115 / 240),
        )
    if bpm is None:
        bpm = int(np.clip(round(240 * bars / duration), 60, 180))
    # Fit the phrase to whole bars. Keep very short pickups short.
    unit = unit or (bpm / 1500 if duration < 1 else bars * 16 / (duration * 100))
    notes = []
    for a, b, n in spans:
        start = min(bars * 16 - 1, round((a - origin) * unit))
        length = max(1, min(bars * 16 - start, round((b - origin) * unit) - start))
        if notes and notes[-1][0] == start:
            continue
        notes.append([start, length, n])
    key = choose_key(notes)
    notes = snap(notes, key)
    return {
        "key": key,
        "genre": "House",
        "bpm": bpm,
        "bars": bars,
        "melody": notes,
        "chords": harmonize(notes, bars),
        "transpose": 12 * round((68 - np.median([n for _, _, n in notes])) / 12),
        "patterns": PATTERNS,
        "swing": 0.12,
        "gain": {k: 1 for k in PARTS},
        "sections": [
            ["keys", "lead"],
            list(PARTS),
            list(PARTS),
            ["bass", "keys", "lead", "hats"],
        ],
    }


def main():
    cli = argparse.ArgumentParser()
    sub = cli.add_subparsers(required=True, dest="action")
    hum = sub.add_parser("hum")
    hum.add_argument("source", type=Path)
    hum.add_argument("--bpm", type=int)
    hum.add_argument("--bars", type=int)
    hum.add_argument(
        "--over",
        type=Path,
        help="Layer the hook on an existing score and extend the loop",
    )
    hum.add_argument("--key", help="Tonic and mode, e.g. B minor")
    sub.add_parser("render").add_argument("source", type=Path)
    for cmd in sub.choices.values():
        cmd.add_argument("output", type=Path)
    hum.add_argument(
        "--live", action="store_true", help="Publish only the editable score"
    )
    args = cli.parse_args()
    if args.action == "hum":
        if (args.bpm is not None and not 40 <= args.bpm <= 240) or (
            args.bars is not None and not 1 <= args.bars <= 96
        ):
            cli.error("Use 40–240 BPM and 1–96 bars.")
        spans = detect(args.source)
        base = json.loads(args.over.read_text()) if args.over else None
        bpm = args.bpm or (base and base["bpm"])
        song = arrange(spans, bpm, args.bars)
        target = args.key or (base and base.get("key")) or song["key"]
        melody = snap(song["melody"], target)
        if base:
            song = expand(base, song["bars"])
            song["bpm"] = bpm
            song["transpose"] = 12 * round(
                (68 - np.median([n for _, _, n in melody])) / 12
            )
            for section in song["sections"]:
                if "lead" not in section:
                    section.append("lead")
        else:
            song["chords"] = harmonize(melody, song["bars"])
        song["key"] = target
        song["melody"] = melody
    else:
        song = json.loads(args.source.read_text())
    args.output.mkdir(exist_ok=True, parents=True)
    score = args.output / "song.json"
    if args.action == "hum" or args.source.resolve() != score.resolve():
        temp = args.output / ".song.json.tmp"
        temp.write_text(json.dumps(song, indent=2) + "\n")
        temp.replace(score)
    print(f"{song['bars']} bars, {song['bpm']} BPM, {len(song['melody'])} notes")
    if getattr(args, "live", False):
        print(args.output / "song.json")
        return
    render(song, args.output)
    print(args.output / "mix.mp3")


if __name__ == "__main__":
    main()
