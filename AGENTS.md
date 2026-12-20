# Making tracks in T3

Use T3 chat for directions and humming. Keep the player open between takes. Use the attached audio path directly. Keep recordings, lyrics, scores and exports private in ignored takes/ unless the user explicitly requests publication.

1. Read README.md. Start the preview with `sh start-preview.sh`. Use this thread’s existing player on environment port 49321 or open it if missing. Never reload a playing tab on musical edits.
2. For live sessions, write only `takes/<fresh-name>/song.json`. Use demo.json as a format example. For a hummed melody run `uv run dj.py hum "/absolute/path/to/hook.mp3" takes/moon-01 --live`. Add --bars or --bpm when known. WAV and M4A also work. Inspect the notes, timing and chords. Spoken instructions describe the arrangement.
3. Start with a short loop when building layer by layer. Include only requested parts in sections. Preserve other parts and tempo on revisions. For a new hum over an existing track, transcribe separately in an ignored temporary directory outside the watched takes/ tree and merge the melody. Prepare the finished score before publishing it with an atomic rename. Keep earlier takes. The preview watches this directory across threads.
4. The browser synthesizes the score directly. While looping, changes apply on the next beat. Mute and solo persist between takes but do not affect exports. Confirm the new take is available at /songs. Keep replies brief. Leave the session empty after a wipe until the user requests new music.
5. Only run `uv run dj.py render takes/moon-01/song.json takes/moon-01` for requested audio or MIDI exports. Check duration and levels with FFmpeg. Embed mix.mp3 using Markdown image syntax and its absolute path. Link the editable score and MIDI. Mention transcription uncertainty.

For code changes run `uv run ruff check`, `uv run ruff format --check` and `uv run pytest -q`. Test the audio worklet with `node --test synth.test.js`.
