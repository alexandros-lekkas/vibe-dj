# Making tracks in T3

Treat a hummed attachment as a melody when the user wants music. Spoken instructions describe the arrangement. Use the attached audio path directly. Keep recordings, lyrics, scores and renders private in ignored takes/ unless the user explicitly requests publication.

1. Read README.md. Pick a fresh take directory like takes/moon-01. Run `uv run dj.py hum "/absolute/path/to/hook.mp3" takes/moon-01`. Add --bars or --bpm when known. WAV and M4A also work.
2. Inspect song.json for octave jumps, odd timing and the suggested chords. Shape the instruments, groove and sections to the request. For a new song without a recording, write an original score using demo.json as a format example.
3. For revisions, copy the score to a fresh take, edit and run `uv run dj.py render takes/moon-02/song.json takes/moon-02`. Keep earlier versions. Extend engine.py if the sound needs it.
4. Check the rendered duration and levels with FFmpeg. Embed mix.mp3 in the reply using Markdown image syntax and its absolute path. Link the editable score and MIDI. Briefly describe creative choices and any transcription uncertainty.

For code changes run `uv run ruff check`, `uv run ruff format --check` and `uv run pytest -q`.
