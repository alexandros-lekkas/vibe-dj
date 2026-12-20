# vibe-dj

Hum a hook, attach it to a T3 thread, and ask for a track. The agent can edit the score and render new takes locally. The engine also runs from a terminal with Python 3.12+, uv and FFmpeg with MP3 support. No model key is needed for rendering.

Try the included 122 BPM house sketch or record a single melody without accompaniment.

```sh
uv run dj.py render demo.json takes/demo
uv run dj.py hum ~/Music/hook.mp3 takes/hook-01 --bars 4 --bpm 118
uv run dj.py render takes/hook-01/song.json takes/hook-02
```

Listen to **mix.mp3**. Each take also includes a stereo 44.1 kHz mix.wav, aligned floating-point WAV stems, song.mid and song.json. Import the stems at time zero with unity gain to recreate the mix. MIDI captures notes and timing. Your DAW supplies its own sounds and effects. Reusing an output directory overwrites its files.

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

## Live studio

Install FFmpeg, run `uv run fetch_samples.py` once, then run `python3 preview.py` and open http://localhost:49321. On Linux with a systemd user session, `sh start-preview.sh` keeps the player available between sessions.

Use **+ Hum** to import up to 90 seconds of a single melody. The browser detects notes locally, estimates a key on an empty song and fits new parts to an existing key. Longer phrases extend the loop. Click a lane to seek, expand it to choose a sound, or use M and S to mute and solo for listening. Change key or genre during playback. The audio thread applies edits on a beat.

Optional text edits use the local Codex CLI signed in with ChatGPT. Only submit directions when you want the prompt and current score sent to OpenAI. This consumes Codex usage. Keep the service on loopback. Anyone who can use the editor can use the signed-in account for song edits.

The project and up to 25 revisions live in browser storage for this origin. Use **Save** for a JSON backup before switching browsers or clearing site data. **Open** reads these studio snapshots. They contain note lanes, distinct from the chord and section format used by the CLI. Browser edits do not write back to disk.

The latest local `takes/<name>/song.json` seeds the studio. Subsequent T3 file revisions join its undo history. Use `uv run dj.py hum hook.mp3 takes/current --live` for a new CLI project. Render the arrangement only when you need exports. The live and offline engines have different effects and mastering.

## Samples

The installer downloads, trims and converts individual samples to mono FLAC locally. The repository excludes audio files.

- [Tone.js Instruments](https://github.com/nbrosowsky/tonejs-instruments) by nbrosowsky provides pitched samples under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).
- [Oramics Sampled](https://github.com/oramics/sampled) hosts the [LM-2](https://github.com/oramics/sampled/tree/master/DM/LM-2) and [Detroit TR-909](https://github.com/oramics/sampled/tree/master/DM/TR-909/Detroit) kits. Check upstream terms before distributing sounds or releasing music, particularly for the Detroit kit where licensing is unclear.

Run `node --test synth.test.js` for the live engine tests.

## Making a full song

Choose a genre to change the default instruments. **Groove** writes its kick, clap and hi-hat patterns across the song and applies its tempo and swing. Undo restores the previous version. **Sounds** auditions a sample when you click its name. Choose a track to replace its sound, or use Layer to double its notes on a new track.

**Arrange** turns a 1–32 bar loop into a Pop, Club or Short arrangement, adding backing for sparse loops. Section names above the timeline are seek buttons. Save downloads the editable JSON with those sections. WAV exports the entire stereo song, including muted tracks. Long exports need enough browser memory to hold the full mix.

See [sound sources and credits](docs/samples.md) for recording licences, generated instruments and the limitations of the legacy kits.
