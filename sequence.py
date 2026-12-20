"""Shared note events for rendering and the preview timeline."""

DRUMS = {"kick": 36, "clap": 39, "hats": 42}
PATTERNS = {
    "kick": "X...X...X...X...",
    "clap": "....X.......X...",
    "hats": "..X..xX...X..xOx",
}
PROGRAMS = {"bass": 38, "keys": 4, "lead": 81}
PARTS = [*DRUMS, *PROGRAMS]


def events(song, part):
    for i, active in enumerate(song["sections"]):
        offset = i * song["bars"] * 16
        if part in song.get("lanes", {}):
            for start, length, pitch, *vel in song["lanes"][part]:
                yield offset + start, length, pitch, vel[0] if vel else 0.85
            continue
        if part not in active:
            continue
        if part == "bass" and "bassline" in song:
            for start, length, pitch in song["bassline"]:
                yield offset + start, length, pitch, 0.96
            continue
        if part == "lead":
            for start, length, n in song["melody"]:
                yield offset + start, length, n + song.get("transpose", 0), 0.94
            continue
        for bar, chord in enumerate(song["chords"]):
            base = offset + bar * 16
            if part == "keys":
                for step, size, vol in [(0, 5, 0.85), (6, 3, 0.72), (12, 3, 0.58)]:
                    for n in chord:
                        yield base + step, size, n + 12, vol
            elif part == "bass":
                root = 33 + (chord[0] - 33) % 12
                for step, size, delta in [
                    (0, 3, 0),
                    (6, 2, 0),
                    (9, 2, 12),
                    (12, 2, 0),
                    (15, 1, 7),
                ]:
                    yield base + step, size, root + delta, 0.92
            else:
                pattern = song.get("patterns", {}).get(part, PATTERNS[part])
                if len(pattern) != 16 or set(pattern) - set(".XxO"):
                    raise ValueError(f"Invalid 16-step pattern for {part}")
                for step, hit in enumerate(pattern):
                    if hit == ".":
                        continue
                    velocity = {"kick": 1, "clap": 0.85, "hats": 0.88}[part]
                    note = 46 if hit == "O" and part == "hats" else DRUMS[part]
                    yield base + step, 1, note, velocity * (0.44 if hit == "x" else 1)
