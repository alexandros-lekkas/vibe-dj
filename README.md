# vibe-dj

Hum a hook, attach it to a T3 thread, and ask for a track. The agent can edit the score and render new takes locally. The engine also runs from a terminal with Python 3.12+, uv and FFmpeg with MP3 support. No model key is needed for rendering.

Try the included 122 BPM house sketch or record a single melody without accompaniment.

```sh
uv run dj.py render demo.json takes/demo
uv run dj.py hum ~/Music/hook.mp3 takes/hook-01 --bars 4 --bpm 118
uv run dj.py render takes/hook-01/song.json takes/hook-02
```

Listen to **mix.mp3**. Each take also includes a stereo 44.1 kHz mix.wav, six aligned floating-point WAV stems, song.mid and song.json. Import the stems at time zero with unity gain to recreate the mix. MIDI captures notes and timing. Your DAW supplies its own sounds and effects. Reusing an output directory overwrites its files.

## Recording a hook

Aim for 4–15 seconds with clear note changes. Pause briefly between repeated notes. FFmpeg decodes the first 90 seconds. Praat estimates one pitch at a time. The engine smooths vibrato, trims the ends, rounds to sixteenths and suggests chords. Slides, background music and breathy notes can confuse it.

With only --bpm, timing follows that grid. With --bars, the phrase stretches to fill the requested loop for clips of at least one second. With neither, the engine guesses a whole number of bars near 115 BPM. Check that guess before arranging a longer song.

## Editing a take

Edit song.json and render it to a fresh directory.

- Each bar has 16 steps in 4/4. Each melody entry holds the zero-based start step, duration in steps and MIDI pitch (60 is middle C). The transpose field shifts the lead in semitones, initially by whole octaves to put it near middle C.
- Chords are lists of MIDI pitches, one list per bar. The first note anchors the bass. The keyboard plays an octave above the written pitches.
- Each section repeats the phrase with the listed instruments. Gain values are linear per instrument. Swing delays odd steps by a fraction of a step.
- Optional patterns for kick, clap and hats each use 16 characters. Use X for an accent, x for a soft hit, O for an open hat and . for a rest. Try `X.....X...X.....` on kick.

Keep recordings and scores in takes/ for local use. Only publish music you intend to share.

Run `uv run ruff check`, `uv run ruff format --check` and `uv run pytest -q` to verify changes.
