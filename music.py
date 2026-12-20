"""Shared tuning and instrument definitions for preview and export."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
KITS = json.loads((ROOT / "kits.json").read_text())
LIBRARY = json.loads((ROOT / "library.json").read_text())
PITCHES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
SCALES = {"minor": [0, 2, 3, 5, 7, 8, 10], "major": [0, 2, 4, 5, 7, 9, 11]}


def choose_key(notes):
    if not notes:
        return "C major"

    def fit(pair):
        root, mode = pair
        scale = SCALES[mode]
        score = sum(
            length * (1 if (pitch - root) % 12 in scale else -2)
            for _, length, pitch in notes
        )
        return (
            score
            + sum((pitch - root) % 12 == 0 for pitch in [notes[0][2], notes[-1][2]])
            + 0.2 * sum((n - root) % 12 == 0 for _, _, n in notes)
        )

    root, mode = max(((i, m) for i in range(12) for m in SCALES), key=fit)
    return f"{PITCHES[root]} {mode}"


def snap(notes, key):
    root, mode = key.split()
    tonic = PITCHES.index(root)
    return [
        [
            a,
            b,
            next(
                p
                for p in (n, n - 1, n + 1)
                if 0 <= p <= 127 and (p - tonic) % 12 in SCALES[mode]
            ),
        ]
        for a, b, n in notes
    ]


def names(song):
    from sequence import PARTS

    extra = song.get("lanes", {})
    for p in extra:
        if (
            not re.fullmatch("[a-z][a-z0-9-]{0,39}", p)
            or p in PARTS
            or p == "constructor"
        ):
            raise ValueError("Invalid lane name")
        if song["instruments"][p] not in LIBRARY:
            raise ValueError("Choose a library instrument")
    return [*PARTS, *extra]


def expand(song, bars):
    """Repeat the existing accompaniment to whole phrases, without truncating the hook."""
    from copy import deepcopy

    out = deepcopy(song)
    size = out["bars"]
    copies = (bars + size - 1) // size
    out["bars"] = size * copies
    out["chords"] *= copies

    def extend(notes):
        return [[i * size * 16 + a, *rest] for i in range(copies) for a, *rest in notes]

    for field in ["melody", "bassline"]:
        if field in out:
            out[field] = extend(out[field])
    for name, notes in out.get("lanes", {}).items():
        out["lanes"][name] = extend(notes)
    return out
